import json
import logging
from datetime import timedelta

from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from django.conf import settings
from django.db import IntegrityError, connection, transaction
from django.db.models import Q
from django.utils import timezone

from . import preview_content
from .models import Business, OutreachQueue, WebsitePreview
from .services.html_check_service import quick_check
from .services.instantly import InstantlyAPIError, InstantlyConfigError, leads as instantly_leads_api
from .services.instantly_service import (
    LeadUploadResult,
    _clean_email,
    add_leads_to_campaign,
    advance_lead_on_preview_view,
)
from .services.outscraper_service import search
from .services.pagespeed_service import score as pagespeed_score
from .services.preview_service import build_preview
from .services.scoring_service import calculate_outdated_score, detect_primary_issue

logger = logging.getLogger(__name__)

# Outscraper search term per Business.category value.
CATEGORY_QUERIES = {
    "plumbing": "plumbers",
    "electricians": "electricians",
    "roofing": "roofing contractors",
    "locksmiths": "locksmiths",
    "cleaners": "cleaning services",
    "removal_companies": "removal companies",
}

LOCATIONS = [
    "Luton", "Bedford", "Watford", "St Albans", "Dunstable",
    "Milton Keynes", "London", "Hemel Hempstead", "Aylesbury",
    "Northampton", "Stevenage", "Hitchin", "Welwyn Garden City",
    "Leighton Buzzard", "Biggleswade", "Flitwick", "Ampthill",
]

# Arbitrary 64-bit integer for PostgreSQL advisory lock serializing outreach claims.
_OUTREACH_ADVISORY_LOCK_ID = 839201475


def _upsert(payload: dict) -> str:
    """Insert or update one business. Returns 'created', 'updated' or 'skipped'."""
    google_id = payload.get("google_id")

    try:
        with transaction.atomic():
            if google_id:
                obj, created = Business.objects.update_or_create(
                    google_id=google_id,
                    defaults=payload,
                )
            else:
                obj, created = Business.objects.update_or_create(
                    name=payload["name"],
                    phone=payload.get("phone"),
                    location=payload["location"],
                    defaults=payload,
                )
    except IntegrityError as exc:
        logger.warning("Skipped %r — integrity error: %s", payload.get("name"), exc)
        return "skipped"

    return "created" if created else "updated"


@shared_task(name="leads.scrape_all_businesses", soft_time_limit=3300, time_limit=3600)
def scrape_all_businesses() -> dict:
    """Scrape every (category, location) combo via Outscraper and upsert results.

    Scheduled monthly by Celery Beat. Safe to run manually as well.
    """
    limit = getattr(settings, "OUTSCRAPER_LIMIT_PER_QUERY", 100)
    totals = {"created": 0, "updated": 0, "skipped": 0, "queries": 0, "errors": 0}

    try:
        for category, query in CATEGORY_QUERIES.items():
            for location in LOCATIONS:
                totals["queries"] += 1
                try:
                    rows = list(search(query, location, category=category, limit=limit))
                except SoftTimeLimitExceeded:
                    raise
                except Exception:
                    logger.exception("Outscraper query failed: %s / %s", category, location)
                    totals["errors"] += 1
                    continue

                per_query = {"created": 0, "updated": 0, "skipped": 0}
                for row in rows:
                    result = _upsert(row)
                    per_query[result] += 1
                    totals[result] += 1

                logger.info(
                    "Scraped %s / %s — %d results (created=%d, updated=%d, skipped=%d)",
                    category, location, len(rows),
                    per_query["created"], per_query["updated"], per_query["skipped"],
                )
    except SoftTimeLimitExceeded:
        totals["timed_out"] = True
        logger.warning("scrape_all_businesses hit soft time limit; partial totals: %s", totals)
        return totals

    logger.info("scrape_all_businesses finished: %s", totals)
    return totals


@shared_task(name="leads.test_single_scrape_task", soft_time_limit=120, time_limit=180)
def test_single_scrape_task() -> str:
    """Debug task: Scrape 1 result and log the RAW JSON response."""
    category = "plumbing"
    query = CATEGORY_QUERIES[category]
    location = LOCATIONS[0]

    search_term = f"{query} in {location}, UK"
    logger.info("DEBUG: Starting test scrape for %r", search_term)

    try:
        results = list(search(query, location, category=category, limit=1))

        if not results:
            logger.warning("DEBUG: No results returned from search.")
            return "No results"

        normalized_data = results[0]
        logger.info("DEBUG: NORMALIZED DATA (READY FOR DB):\n%s", json.dumps(normalized_data, indent=2))

        if normalized_data.get("email"):
            logger.info("DEBUG: SUCCESS! Found email: %s", normalized_data["email"])
        else:
            logger.warning("DEBUG: No email found for %s", normalized_data["name"])

        return "Success - check logs"
    except Exception as e:
        logger.error("DEBUG: Test scrape failed: %s", e)
        return f"Failed: {e}"


# ---------------------------------------------------------------------------
# Website audit pipeline
# ---------------------------------------------------------------------------


def _select_audit_candidates(batch_size: int, refresh_days: int):
    """Never-audited first, then audits older than refresh_days."""
    stale_cutoff = timezone.now() - timedelta(days=refresh_days)
    return (
        Business.objects
        .filter(has_website=True, website__isnull=False)
        .exclude(website="")
        .filter(Q(last_audited_at__isnull=True) | Q(last_audited_at__lt=stale_cutoff))
        .order_by("last_audited_at")  # NULLs first on PostgreSQL ASC
        [:batch_size]
    )


def _enqueue_outreach(business: Business, reason: str) -> bool:
    """Queue a business for email outreach if eligible and never contacted."""
    if not business.email or business.do_not_contact or business.instantly_added_at:
        return False

    if OutreachQueue.objects.filter(
        business=business,
        status=OutreachQueue.STATUS_SENT,
    ).exists():
        return False

    try:
        with transaction.atomic():
            OutreachQueue.objects.create(
                business=business,
                status=OutreachQueue.STATUS_QUEUED,
                reason=reason,
                scheduled_at=timezone.now(),
            )
    except IntegrityError:
        # Already has an active (queued/sending) entry for this business.
        return False
    return True


@shared_task(name="leads.audit_website_batch", soft_time_limit=1800, time_limit=2100)
def audit_website_batch() -> dict:
    """Score one batch of business websites via PageSpeed Insights."""
    batch_size = getattr(settings, "AUDIT_BATCH_SIZE", 50)
    threshold = getattr(settings, "AUDIT_OUTDATED_THRESHOLD", 50)
    refresh_days = getattr(settings, "AUDIT_REFRESH_DAYS", 30)

    candidates = list(_select_audit_candidates(batch_size, refresh_days))
    stats = {
        "examined": len(candidates),
        "html_failed": 0,
        "scored": 0,
        "errors": 0,
        "queued": 0,
    }

    try:
        for business in candidates:
            try:
                _audit_one(business, threshold, stats)
            except SoftTimeLimitExceeded:
                raise
            except Exception:
                logger.exception("Audit crashed for business %s", business.pk)
                business.audit_status = Business.AUDIT_ERROR
                business.last_audited_at = timezone.now()
                business.save(update_fields=["audit_status", "last_audited_at", "updated_at"])
                stats["errors"] += 1
    except SoftTimeLimitExceeded:
        stats["timed_out"] = True
        logger.warning("audit_website_batch hit soft time limit; partial stats: %s", stats)
        return stats

    logger.info("audit_website_batch finished: %s", stats)
    return stats


@shared_task(name="leads.audit_single_business", soft_time_limit=180, time_limit=240)
def audit_single_business(business_id: int) -> dict:
    """Audit a single business by ID (HTML check + PageSpeed)."""
    threshold = getattr(settings, "AUDIT_OUTDATED_THRESHOLD", 50)
    stats = {"html_failed": 0, "scored": 0, "errors": 0, "queued": 0}

    try:
        business = Business.objects.get(pk=business_id)
        if not business.website:
            return {"error": "Business has no website"}

        _audit_one(business, threshold, stats)
    except Business.DoesNotExist:
        return {"error": f"Business {business_id} not found"}
    except Exception as e:
        logger.exception("Manual audit failed for business %s", business_id)
        return {"error": str(e)}

    return stats


def _audit_one(business: Business, threshold: int, stats: dict) -> None:
    now = timezone.now()
    url = business.website

    # 1 + 2. Quick HTML check + filter
    html = quick_check(url)
    business.html_check_passed = html.ok
    business.html_status_code = html.status_code
    if not html.ok:
        business.audit_status = Business.AUDIT_HTML_FAILED
        business.audit_notes = html.reason
        business.audit_issue = "isn't loading properly right now"
        business.is_outdated = False
        business.last_audited_at = now
        business.save()
        stats["html_failed"] += 1
        logger.info("HTML check failed for %s: %s", url, html.reason)
        return

    # 3. PageSpeed mobile + desktop
    mobile = pagespeed_score(url, strategy="mobile")
    desktop = pagespeed_score(url, strategy="desktop")

    business.pagespeed_mobile_performance = mobile.performance
    business.pagespeed_mobile_accessibility = mobile.accessibility
    business.pagespeed_mobile_seo = mobile.seo
    business.pagespeed_mobile_best_practices = mobile.best_practices

    business.pagespeed_desktop_performance = desktop.performance
    business.pagespeed_desktop_accessibility = desktop.accessibility
    business.pagespeed_desktop_seo = desktop.seo
    business.pagespeed_desktop_best_practices = desktop.best_practices

    if not mobile.ok and not desktop.ok:
        business.audit_status = Business.AUDIT_ERROR
        business.audit_notes = f"mobile: {mobile.error} | desktop: {desktop.error}"
        business.last_audited_at = now
        business.save()
        stats["errors"] += 1
        return

    # 4. Comprehensive Scoring
    score, priority = calculate_outdated_score(
        url=url,
        html=html.html or "",
        mobile_pagespeed=mobile.performance,
    )

    business.outdated_score = score
    business.outdated_priority = priority
    business.audit_issue = detect_primary_issue(
        url=url,
        html=html.html or "",
        mobile_pagespeed=mobile.performance,
        mobile_seo=mobile.seo,
        trade=preview_content.trade_noun(business.category),
        town=(business.location or "").strip(),
        business_name=business.name,
        has_website=True,
        html_check_passed=True,
    )
    business.is_outdated = priority in ("high", "medium")
    business.audit_status = Business.AUDIT_SCORED
    business.audit_notes = ""
    business.last_audited_at = now
    business.save()
    stats["scored"] += 1

    # 5. Outdated -> generate a personalised preview, then queue outreach.
    if business.is_outdated:
        generate_preview_for_business.delay(business.pk)
        reason = f"score {score} ({priority} priority)"
        if _enqueue_outreach(business, reason):
            stats["queued"] += 1
            logger.info("Queued outreach for %s — %s", business.name, reason)


# ---------------------------------------------------------------------------
# Outreach queue processing & recovery
# ---------------------------------------------------------------------------


def _reset_stale_sending(now=None) -> int:
    """Return rows stuck in 'sending' beyond the timeout back to 'queued'."""
    now = now or timezone.now()
    stale_minutes = getattr(settings, "OUTREACH_STALE_SENDING_MINUTES", 15)
    cutoff = now - timedelta(minutes=stale_minutes)
    reset_count = OutreachQueue.objects.filter(
        status=OutreachQueue.STATUS_SENDING,
        updated_at__lt=cutoff,
    ).update(
        status=OutreachQueue.STATUS_QUEUED,
        scheduled_at=now,
        last_error="Reset from stuck sending state",
        updated_at=now,
    )
    if reset_count:
        logger.warning("Reset %d stale 'sending' outreach entries back to queued", reset_count)
    return reset_count


@shared_task(name="leads.reset_stuck_sending_outreach", soft_time_limit=60, time_limit=90)
def reset_stuck_sending_outreach() -> dict:
    """Periodic task to recover OutreachQueue rows orphaned in 'sending'."""
    return {"reset": _reset_stale_sending()}


def _claim_outreach_batch(daily_limit: int, batch_cap: int) -> tuple[list[OutreachQueue], int, bool]:
    """Atomically reserve up to ``daily_limit`` due rows into ``STATUS_SENDING``.

    Returns ``(claimed_entries, sent_today, daily_limit_reached)``.
    """
    now = timezone.now()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    with transaction.atomic():
        if connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock(%s)", [_OUTREACH_ADVISORY_LOCK_ID])

        sent_today = OutreachQueue.objects.filter(
            status=OutreachQueue.STATUS_SENT,
            sent_at__gte=day_start,
        ).count()
        in_flight = OutreachQueue.objects.filter(
            status=OutreachQueue.STATUS_SENDING,
        ).count()

        remaining = max(0, daily_limit - sent_today - in_flight)
        if remaining == 0:
            return [], sent_today, True

        take = min(remaining, batch_cap)
        claimed = list(
            OutreachQueue.objects
            .select_for_update(skip_locked=True)
            .filter(status=OutreachQueue.STATUS_QUEUED, scheduled_at__lte=now)
            .select_related("business")
            .order_by("scheduled_at", "id")[:take]
        )
        if claimed:
            OutreachQueue.objects.filter(pk__in=[e.pk for e in claimed]).update(
                status=OutreachQueue.STATUS_SENDING,
                updated_at=now,
            )
            for entry in claimed:
                entry.status = OutreachQueue.STATUS_SENDING

    return claimed, sent_today, False


def _apply_upload_result(entry: OutreachQueue, result: LeadUploadResult, max_attempts: int, stats: dict) -> None:
    """Persist the outcome of an Instantly upload attempt onto an OutreachQueue row."""
    now = timezone.now()

    if result.is_sent_equivalent:
        entry.status = OutreachQueue.STATUS_SENT
        entry.sent_at = now
        entry.last_error = "" if result.status == "uploaded" else result.detail[:500]
        entry.save(update_fields=["status", "sent_at", "last_error", "updated_at"])
        stats["sent"] += 1
        return

    if result.status == "blocklisted":
        entry.status = OutreachQueue.STATUS_SKIPPED
        entry.reason = result.detail[:255]
        entry.last_error = ""
        entry.save(update_fields=["status", "reason", "last_error", "updated_at"])
        stats["skipped"] += 1
        return

    if result.status == "invalid":
        entry.status = OutreachQueue.STATUS_FAILED
        entry.attempts += 1
        entry.last_error = result.detail[:1000]
        entry.save(update_fields=["status", "attempts", "last_error", "updated_at"])
        stats["failed"] += 1
        return

    # "retry" or "no_preview" -> exponential backoff up to max_attempts
    if result.status == "no_preview":
        generate_preview_for_business.delay(entry.business_id)

    entry.attempts += 1
    entry.last_error = result.detail[:1000]
    if entry.attempts >= max_attempts:
        entry.status = OutreachQueue.STATUS_FAILED
        entry.save(update_fields=["status", "attempts", "last_error", "updated_at"])
        stats["failed"] += 1
    else:
        delay_minutes = min(15 * (2 ** (entry.attempts - 1)), 24 * 60)
        entry.status = OutreachQueue.STATUS_QUEUED
        entry.scheduled_at = now + timedelta(minutes=delay_minutes)
        entry.save(update_fields=["status", "attempts", "last_error", "scheduled_at", "updated_at"])
        stats["retried"] += 1


@shared_task(name="leads.process_outreach_queue", soft_time_limit=300, time_limit=360)
def process_outreach_queue() -> dict:
    """Send queued outreach emails via Instantly API — locked, gated, and rate-limited."""
    if not getattr(settings, "OUTREACH_ENABLED", False):
        logger.info("Outreach is OFF (OUTREACH_ENABLED=False) — not sending.")
        return {"sent": 0, "failed": 0, "skipped": 0, "retried": 0, "disabled": True}

    _reset_stale_sending()

    daily_limit = getattr(settings, "OUTREACH_DAILY_LIMIT", 50)
    batch_cap = getattr(settings, "OUTREACH_BATCH_SIZE", daily_limit)
    max_attempts = getattr(settings, "OUTREACH_MAX_ATTEMPTS", 5)

    claimed, sent_today, limit_reached = _claim_outreach_batch(daily_limit, batch_cap)
    if limit_reached:
        logger.info("Daily outreach limit reached (%d) — nothing more today.", daily_limit)
        return {
            "sent": 0,
            "failed": 0,
            "skipped": 0,
            "retried": 0,
            "daily_limit_reached": True,
        }

    stats = {
        "sent": 0,
        "failed": 0,
        "skipped": 0,
        "retried": 0,
        "daily_limit": daily_limit,
        "sent_today": sent_today,
    }
    if not claimed:
        return stats

    already_sent_ids = set(
        OutreachQueue.objects.filter(
            business_id__in=[e.business_id for e in claimed],
            status=OutreachQueue.STATUS_SENT,
        ).values_list("business_id", flat=True)
    )

    to_upload: list[OutreachQueue] = []
    for entry in claimed:
        business = entry.business
        if business.do_not_contact:
            entry.status = OutreachQueue.STATUS_SKIPPED
            entry.reason = f"do_not_contact ({business.do_not_contact_reason or 'opted out'})"[:255]
            entry.save(update_fields=["status", "reason", "updated_at"])
            stats["skipped"] += 1
        elif entry.business_id in already_sent_ids:
            entry.status = OutreachQueue.STATUS_SKIPPED
            entry.reason = "Already sent previously"
            entry.save(update_fields=["status", "reason", "updated_at"])
            stats["skipped"] += 1
        elif not business.email:
            entry.status = OutreachQueue.STATUS_SKIPPED
            entry.reason = "No email address"
            entry.save(update_fields=["status", "reason", "updated_at"])
            stats["skipped"] += 1
        else:
            to_upload.append(entry)

    if not to_upload:
        return stats

    results = add_leads_to_campaign([entry.business for entry in to_upload])
    for entry in to_upload:
        result = results.get(
            entry.business_id,
            LeadUploadResult("retry", "Missing result from Instantly bulk upload"),
        )
        _apply_upload_result(entry, result, max_attempts, stats)

    return stats


# ---------------------------------------------------------------------------
# Website preview generation (Stage 2)
# ---------------------------------------------------------------------------


@shared_task(name="leads.generate_preview_for_business", soft_time_limit=60, time_limit=90)
def generate_preview_for_business(business_id: int) -> dict:
    """Build (or refresh) the personalised preview site for one business."""
    try:
        business = Business.objects.get(pk=business_id)
    except Business.DoesNotExist:
        return {"error": f"Business {business_id} not found"}

    try:
        preview = build_preview(business)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Preview generation failed for business %s", business_id)
        return {"error": str(exc)}

    return {
        "preview_id": preview.pk,
        "slug": preview.slug,
        "color_primary": preview.color_primary,
        "color_source": preview.color_source,
        "expires_at": preview.expires_at.isoformat(),
    }


@shared_task(name="leads.generate_missing_previews", soft_time_limit=120, time_limit=180)
def generate_missing_previews(limit: int | None = None) -> dict:
    """Backfill previews for outdated or no-website businesses that don't have one yet."""
    limit = limit or getattr(settings, "PREVIEW_BACKFILL_BATCH", 100)
    candidates = list(
        Business.objects.filter(
            Q(is_outdated=True)
            | (Q(has_website=False, email__isnull=False) & ~Q(email="")),
            previews__isnull=True,
        )[:limit]
    )
    for business in candidates:
        generate_preview_for_business.delay(business.pk)

    logger.info("generate_missing_previews queued %d previews", len(candidates))
    return {"queued": len(candidates)}


def _fetch_instantly_campaign_emails_checked(
    campaign_ids: list[str],
    max_pages: int = 50,
) -> tuple[dict[str, tuple[str, str]], bool]:
    """Return ``({email_lower: (lead_id, campaign_id)}, complete)`` for leads in Instantly.

    ``complete`` is ``False`` if any campaign hit ``max_pages`` so callers know not
    to treat unreturned leads as deleted from Instantly.
    """
    import os

    api_key = os.getenv("INSTANTLY_API_KEY") or getattr(settings, "INSTANTLY_API_KEY", None)
    if not api_key or not campaign_ids:
        return {}, False

    found: dict[str, tuple[str, str]] = {}
    complete = True
    for cid in campaign_ids:
        starting_after: str | None = None
        finished_campaign = False
        for _ in range(max_pages):
            data = instantly_leads_api.list_leads(
                campaign=cid,
                limit=100,
                starting_after=starting_after,
            )
            items = data.get("items", []) if isinstance(data, dict) else []
            for item in items:
                if not isinstance(item, dict):
                    continue
                email = (item.get("email") or "").strip().lower()
                lead_id = str(item.get("id") or "").strip()
                if email and email not in found:
                    found[email] = (lead_id, cid)
            next_cursor = data.get("next_starting_after") if isinstance(data, dict) else None
            if not next_cursor or not items:
                finished_campaign = True
                break
            starting_after = str(next_cursor)
        if not finished_campaign:
            complete = False
    return found, complete


def _fetch_instantly_campaign_emails(campaign_ids: list[str], max_pages: int = 50) -> dict[str, tuple[str, str]]:
    """Return ``{email_lower: (lead_id, campaign_id)}`` for leads already in Instantly."""
    found, _ = _fetch_instantly_campaign_emails_checked(campaign_ids, max_pages=max_pages)
    return found


def _configured_instantly_campaign_ids() -> list[str]:
    import os

    campaign_ids: list[str] = []
    for raw in (
        os.getenv("INSTANTLY_CAMPAIGN_ID") or getattr(settings, "INSTANTLY_CAMPAIGN_ID", ""),
        os.getenv("INSTANTLY_NO_WEBSITE_CAMPAIGN_ID") or getattr(settings, "INSTANTLY_NO_WEBSITE_CAMPAIGN_ID", ""),
    ):
        cid = (raw or "").strip()
        if cid and cid not in campaign_ids:
            campaign_ids.append(cid)
    return campaign_ids


def reconcile_instantly_leads(
    *,
    campaign_ids: list[str] | None = None,
    include_all_campaigns: bool = False,
    clear_missing: bool = True,
    max_pages: int = 50,
) -> dict:
    """Two-way sync between local ``Business.instantly_added_at`` and Instantly.

    - Marks local businesses found in Instantly as added (and refreshes IDs).
    - Clears ``instantly_added_at`` / ``instantly_lead_id`` / ``instantly_campaign_id``
      when a lead was removed from Instantly (only when every queried campaign
      finished paginating cleanly without errors).
    """
    from .services.instantly import campaigns as instantly_campaigns_api

    target_ids: list[str] = []
    for cid in (campaign_ids if campaign_ids is not None else _configured_instantly_campaign_ids()):
        clean = (cid or "").strip()
        if clean and clean not in target_ids:
            target_ids.append(clean)

    all_campaigns_listed = True
    if include_all_campaigns:
        try:
            starting_after: str | None = None
            listed_complete = False
            for _ in range(10):
                resp = instantly_campaigns_api.list_campaigns(limit=100, starting_after=starting_after)
                items = resp.get("items", []) if isinstance(resp, dict) else []
                for item in items:
                    if isinstance(item, dict):
                        cid = str(item.get("id") or "").strip()
                        if cid and cid not in target_ids:
                            target_ids.append(cid)
                next_cursor = resp.get("next_starting_after") if isinstance(resp, dict) else None
                if not next_cursor or not items:
                    listed_complete = True
                    break
                starting_after = str(next_cursor)
            all_campaigns_listed = listed_complete
        except (InstantlyConfigError, InstantlyAPIError, Exception) as exc:  # noqa: BLE001
            all_campaigns_listed = False
            logger.warning("Could not list all Instantly campaigns for sync: %s", exc)

    if not target_ids:
        return {
            "campaigns_checked": 0,
            "instantly_emails_found": 0,
            "marked_added": 0,
            "cleared_removed": 0,
            "complete": False,
        }

    instantly_emails, fetch_complete = _fetch_instantly_campaign_emails_checked(target_ids, max_pages=max_pages)
    target_id_set = set(target_ids)
    now = timezone.now()

    all_with_email = list(
        Business.objects
        .filter(email__isnull=False)
        .exclude(email="")
    )

    marked_added_ids: list[int] = []
    cleared_removed_ids: list[int] = []

    for biz in all_with_email:
        email_lower = (biz.email or "").strip().lower()
        match = instantly_emails.get(email_lower)

        if match:
            lead_id, cid = match
            update_fields: list[str] = []
            if not biz.instantly_added_at:
                biz.instantly_added_at = now
                update_fields.append("instantly_added_at")
                marked_added_ids.append(biz.pk)
            if lead_id and biz.instantly_lead_id != lead_id[:100]:
                biz.instantly_lead_id = lead_id[:100]
                update_fields.append("instantly_lead_id")
            if cid and biz.instantly_campaign_id != cid[:100]:
                biz.instantly_campaign_id = cid[:100]
                update_fields.append("instantly_campaign_id")
            if update_fields:
                update_fields.append("updated_at")
                biz.save(update_fields=update_fields)
        elif (
            clear_missing
            and fetch_complete
            and (not include_all_campaigns or all_campaigns_listed)
            and biz.instantly_added_at is not None
        ):
            # Don't clear a lead known to belong to a campaign we didn't scan.
            if not biz.instantly_campaign_id or biz.instantly_campaign_id in target_id_set:
                biz.instantly_added_at = None
                biz.instantly_lead_id = ""
                biz.instantly_campaign_id = ""
                biz.save(
                    update_fields=[
                        "instantly_added_at",
                        "instantly_lead_id",
                        "instantly_campaign_id",
                        "updated_at",
                    ]
                )
                cleared_removed_ids.append(biz.pk)

    if marked_added_ids:
        OutreachQueue.objects.filter(
            business_id__in=marked_added_ids,
            status=OutreachQueue.STATUS_QUEUED,
        ).update(
            status=OutreachQueue.STATUS_SENT,
            sent_at=now,
            last_error="Synced from existing Instantly campaign",
            updated_at=now,
        )

    return {
        "campaigns_checked": len(target_ids),
        "instantly_emails_found": len(instantly_emails),
        "marked_added": len(marked_added_ids),
        "cleared_removed": len(cleared_removed_ids),
        "complete": fetch_complete and (not include_all_campaigns or all_campaigns_listed),
    }


def _sync_existing_instantly_leads() -> int:
    """Reconcile local businesses against configured Instantly campaigns."""
    try:
        res = reconcile_instantly_leads(include_all_campaigns=False, clear_missing=True)
        return int(res.get("marked_added", 0))
    except (InstantlyConfigError, InstantlyAPIError, Exception) as exc:  # noqa: BLE001
        logger.warning("Instantly lead sync skipped during unadded-email check: %s", exc)
        return 0


def _outreach_eligibility_reason(business: Business) -> str | None:
    """Return a queue reason if the business qualifies for an outreach campaign, else None."""
    has_site = bool(business.has_website and business.website)
    if not has_site:
        return "no website"
    if business.is_outdated:
        score = business.outdated_score
        priority = business.outdated_priority or "outdated"
        return f"score {score} ({priority} priority)" if score is not None else "outdated website"
    if business.audit_status == Business.AUDIT_HTML_FAILED:
        return "website HTML check failed"
    return None


@shared_task(name="leads.check_unadded_emails", soft_time_limit=300, time_limit=360)
def check_unadded_emails(
    sync_instantly: bool = True,
    enqueue_eligible: bool = True,
) -> dict:
    """Daily audit of businesses with emails that have not yet been added to Instantly.

    1. Reconciles any un-added local emails that already exist in Instantly campaigns.
    2. Inspects all remaining businesses with an email and ``instantly_added_at__isnull=True``.
    3. Queues eligible leads (outdated, HTML-failed, or no-website) into ``OutreachQueue``
       and triggers preview generation if missing.
    """
    synced = _sync_existing_instantly_leads() if sync_instantly else 0

    with_email_qs = Business.objects.filter(email__isnull=False).exclude(email="")
    unadded = list(
        with_email_qs
        .filter(instantly_added_at__isnull=True)
        .prefetch_related("previews")
        .order_by("-is_outdated", "id")
    )

    stats = {
        "checked_with_email": with_email_qs.count(),
        "already_in_instantly_synced": synced,
        "unadded_total": len(unadded),
        "eligible_unadded": 0,
        "newly_queued": 0,
        "previews_queued": 0,
        "already_queued": 0,
        "skipped_do_not_contact": 0,
        "skipped_invalid_email": 0,
        "skipped_previous_queue": 0,
        "pending_audit_or_modern_site": 0,
    }

    if not unadded:
        logger.info("check_unadded_emails finished: %s", stats)
        return stats

    existing_queue_statuses: dict[int, set[str]] = {}
    for biz_id, status in OutreachQueue.objects.filter(
        business_id__in=[b.pk for b in unadded]
    ).values_list("business_id", "status"):
        existing_queue_statuses.setdefault(biz_id, set()).add(status)

    for business in unadded:
        if business.do_not_contact:
            stats["skipped_do_not_contact"] += 1
            continue

        if not _clean_email(business.email):
            stats["skipped_invalid_email"] += 1
            continue

        reason = _outreach_eligibility_reason(business)
        if not reason:
            stats["pending_audit_or_modern_site"] += 1
            continue

        stats["eligible_unadded"] += 1
        statuses = existing_queue_statuses.get(business.pk, set())

        if OutreachQueue.STATUS_QUEUED in statuses or OutreachQueue.STATUS_SENDING in statuses:
            stats["already_queued"] += 1
            continue

        if statuses & {OutreachQueue.STATUS_SENT, OutreachQueue.STATUS_FAILED, OutreachQueue.STATUS_SKIPPED}:
            stats["skipped_previous_queue"] += 1
            continue

        if enqueue_eligible:
            if not business.previews.all():
                generate_preview_for_business.delay(business.pk)
                stats["previews_queued"] += 1
            if _enqueue_outreach(business, reason):
                stats["newly_queued"] += 1

    logger.info("check_unadded_emails finished: %s", stats)
    return stats


@shared_task(name="leads.expire_old_previews", soft_time_limit=120, time_limit=180)
def expire_old_previews() -> dict:
    """Delete unclaimed previews past their expiry to manage storage."""
    now = timezone.now()
    stale = WebsitePreview.objects.filter(is_claimed=False, expires_at__lt=now)
    count = stale.count()
    stale.delete()
    logger.info("expire_old_previews removed %d expired previews", count)
    return {"deleted": count}


@shared_task(name="leads.handle_preview_viewed", soft_time_limit=30, time_limit=45)
def handle_preview_viewed(preview_id: int) -> dict:
    """Stop-on-view handler: skip Email 2 and move prospect to Email 3 when un-replied."""
    try:
        preview = WebsitePreview.objects.select_related("business").get(pk=preview_id)
    except WebsitePreview.DoesNotExist:
        return {"status": "skipped", "reason": "preview_not_found"}

    return advance_lead_on_preview_view(preview)
