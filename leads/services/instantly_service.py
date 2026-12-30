import logging
import os
import re
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from typing import Iterable, Literal

import requests
from django.conf import settings
from django.utils import timezone

from .. import preview_content
from .instantly import InstantlyAPIError, InstantlyConfigError, leads as instantly_leads_api
from .preview_service import build_preview
from .scoring_service import derive_issue_for_business

logger = logging.getLogger(__name__)

INSTANTLY_URL = "https://api.instantly.ai/api/v2/leads/add"
REQUEST_TIMEOUT = 15
MAX_RETRIES = 3
BULK_CHUNK_SIZE = 100

# The preview must stay alive for the whole email sequence, not just at add time.
MIN_PREVIEW_DAYS_REMAINING = 14

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ROLE_PREFIXES = {
    "noreply", "no-reply", "donotreply", "do-not-reply",
    "postmaster", "abuse", "webmaster", "mailer-daemon", "devnull",
}
DISALLOWED_DOMAINS = {
    "example.com", "example.org", "example.net", "test.com",
    "domain.com", "email.com", "yoursite.com", "yourdomain.com",
    "wixpress.com", "sentry.io", "sentry-next.wixpress.com",
}

UploadStatus = Literal[
    "uploaded",
    "duplicate",
    "blocklisted",
    "invalid",
    "retry",
    "no_preview",
]


@dataclass(frozen=True)
class LeadUploadResult:
    status: UploadStatus
    detail: str = ""

    @property
    def is_sent_equivalent(self) -> bool:
        return self.status in ("uploaded", "duplicate")


def _clean_email(raw: str | None) -> str | None:
    """Normalize and validate an email. Returns None if unusable."""
    if not raw:
        return None
    email = raw.strip().lower()
    if not EMAIL_RE.match(email):
        return None
    local, domain = email.split("@", 1)
    if local in ROLE_PREFIXES:
        return None
    if domain in DISALLOWED_DOMAINS or domain.endswith(".wixpress.com"):
        return None
    return email


def _ensure_usable_preview(business):
    """Return a live WebsitePreview with enough lifetime left, refreshing if needed."""
    min_days = MIN_PREVIEW_DAYS_REMAINING
    cutoff = timezone.now() + timedelta(days=min_days)
    preview = business.previews.defer("rendered_html").order_by("-created_at").first()

    if preview and not preview.is_expired:
        expires_at = getattr(preview, "expires_at", None)
        if not expires_at or expires_at >= cutoff:
            if preview.public_url:
                return preview, ""

    # Missing, expired, or expiring too soon -> generate/refresh right now.
    try:
        preview = build_preview(business)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to build/refresh preview for %s: %s", business.name, exc)
        return None, f"preview generation failed: {exc}"

    if not preview or not preview.public_url:
        return None, "preview missing public URL"

    return preview, ""


def _extend_preview_expiry(preview) -> None:
    """Ensure an unclaimed preview outlives the outbound sequence after upload."""
    if not preview or preview.is_claimed:
        return
    extend_days = getattr(settings, "OUTREACH_PREVIEW_EXTEND_DAYS", 30)
    target = timezone.now() + timedelta(days=extend_days)
    if not preview.expires_at or preview.expires_at < target:
        preview.expires_at = target
        preview.save(update_fields=["expires_at", "updated_at"])


def _post_with_retry(payload: dict, headers: dict) -> requests.Response | None:
    """POST to Instantly, retrying on 429 / 5xx / network errors with backoff."""
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.post(
                INSTANTLY_URL, json=payload, headers=headers, timeout=REQUEST_TIMEOUT
            )
            if response.status_code == 429 or response.status_code >= 500:
                last_error = f"{response.status_code} - {response.text[:300]}"
                logger.warning(
                    "Instantly transient error (attempt %d/%d): %s",
                    attempt, MAX_RETRIES, last_error,
                )
                if attempt < MAX_RETRIES:
                    time.sleep(2 ** attempt)
                continue
            return response
        except requests.RequestException as exc:
            last_error = str(exc)
            logger.warning(
                "Instantly request failed (attempt %d/%d): %s",
                attempt, MAX_RETRIES, last_error,
            )
            if attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)

    logger.error("Instantly request failed after %d attempts: %s", MAX_RETRIES, last_error)
    return None


def build_lead_merge_variables(business, preview_url: str) -> dict[str, str]:
    """Build all pipeline merge tags expected by the 4-step email flow."""
    category_name = dict(business.CATEGORY_CHOICES).get(business.category, "business").lower()
    trade = preview_content.trade_noun(business.category)
    town = (business.location or "").strip() or "your area"
    first_name = (getattr(business, "first_name", "") or "").strip() or "there"
    issue = derive_issue_for_business(business)
    has_site = bool(business.has_website and business.website)
    opening_line = (
        f"I was looking at {trade}s in {town} and noticed {business.name}'s website {issue}."
        if has_site
        else f"I was looking at {trade}s in {town} and {issue}."
    )
    mobile_perf = (
        str(int(business.pagespeed_mobile_performance))
        if business.pagespeed_mobile_performance is not None
        else ""
    )
    return {
        "first_name": first_name,
        "business_name": business.name,
        "trade": trade,
        "town": town,
        "preview_url": preview_url,
        "issue": issue,
        "opening_line": opening_line,
        "has_website": "true" if has_site else "false",
        # Legacy fields preserved for any existing campaigns/templates
        "category": category_name,
        "mobile_performance": mobile_perf,
        "location": business.location or "",
    }


def _build_lead_dict(business, email: str, preview_url: str) -> dict:
    variables = build_lead_merge_variables(business, preview_url)
    return {
        "email": email,
        "first_name": variables["first_name"],
        "company_name": business.name,
        "website": business.website or "",
        "custom_variables": variables,
    }


def _classify_non_uploaded(data: dict) -> UploadStatus | None:
    """Return an unambiguous status when all non-uploaded leads share one bucket."""
    dup_count = int(data.get("duplicated_leads", 0) or 0) + int(data.get("skipped_count", 0) or 0) + int(data.get("duplicate_email_count", 0) or 0)
    block_count = int(data.get("in_blocklist", 0) or 0)
    invalid_count = int(data.get("invalid_email_count", 0) or 0) + int(data.get("incomplete_count", 0) or 0)

    active_buckets = [
        name for name, count in (
            ("duplicate", dup_count),
            ("blocklisted", block_count),
            ("invalid", invalid_count),
        )
        if count > 0
    ]
    if len(active_buckets) == 1:
        return active_buckets[0]  # type: ignore[return-value]
    return None


def _upload_chunk(chunk_items: list[tuple], headers: dict, campaign_id: str) -> dict[int, LeadUploadResult]:
    """Send one batch of pre-validated `(business, email, preview, lead_dict)` items."""
    payload = {
        "campaign_id": campaign_id,
        "skip_if_in_workspace": True,
        "skip_if_in_campaign": True,
        "leads": [item[3] for item in chunk_items],
    }

    response = _post_with_retry(payload, headers)
    if response is None:
        return {
            biz.pk: LeadUploadResult("retry", "Instantly API unreachable after retries")
            for biz, _, _, _ in chunk_items
        }

    if response.status_code in (401, 403):
        detail = f"Instantly auth error {response.status_code}: {response.text[:200]}"
        logger.error(detail)
        return {biz.pk: LeadUploadResult("retry", detail) for biz, _, _, _ in chunk_items}

    if response.status_code not in (200, 201):
        detail = f"Instantly HTTP {response.status_code}: {response.text[:200]}"
        logger.error(detail)
        if len(chunk_items) > 1 and 400 <= response.status_code < 500:
            results: dict[int, LeadUploadResult] = {}
            for single in chunk_items:
                results.update(_upload_chunk([single], headers, campaign_id))
            return results
        status: UploadStatus = "invalid" if 400 <= response.status_code < 500 else "retry"
        return {biz.pk: LeadUploadResult(status, detail) for biz, _, _, _ in chunk_items}

    try:
        data = response.json()
    except ValueError:
        detail = f"Instantly returned non-JSON body: {response.text[:200]}"
        logger.error(detail)
        return {biz.pk: LeadUploadResult("retry", detail) for biz, _, _, _ in chunk_items}

    uploaded_count = int(data.get("leads_uploaded", 0) or 0)
    created_leads = data.get("created_leads")

    created_indices: dict[int, str] = {}
    created_emails: dict[str, str] = {}
    if isinstance(created_leads, list):
        for entry in created_leads:
            if isinstance(entry, dict):
                lead_id = str(entry.get("id") or "").strip()
                if isinstance(entry.get("index"), int):
                    created_indices[entry["index"]] = lead_id
                if entry.get("email"):
                    created_emails[str(entry["email"]).strip().lower()] = lead_id
    elif uploaded_count == len(chunk_items) and uploaded_count > 0:
        created_indices = {i: "" for i in range(len(chunk_items))}

    results: dict[int, LeadUploadResult] = {}
    unresolved: list[tuple] = []

    for idx, item in enumerate(chunk_items):
        biz, email, preview, _ = item
        if idx in created_indices or email in created_emails:
            lead_id = created_indices.get(idx) or created_emails.get(email) or ""
            _mark_business_uploaded(biz, preview, lead_id=lead_id, campaign_id=campaign_id)
            results[biz.pk] = LeadUploadResult("uploaded", "uploaded to Instantly")
        else:
            unresolved.append(item)

    if not unresolved:
        return results

    bucket = _classify_non_uploaded(data)
    if bucket is not None:
        for biz, email, preview, _ in unresolved:
            if bucket == "duplicate":
                _mark_business_uploaded(biz, preview, campaign_id=campaign_id)
                results[biz.pk] = LeadUploadResult("duplicate", f"already in Instantly: {data}")
            elif bucket == "blocklisted":
                results[biz.pk] = LeadUploadResult("blocklisted", f"blocklisted in Instantly: {data}")
            else:
                results[biz.pk] = LeadUploadResult("invalid", f"rejected by Instantly: {data}")
        return results

    # Mixed reasons in a multi-lead batch: re-check unresolved leads singly.
    if len(chunk_items) > 1:
        for single in unresolved:
            results.update(_upload_chunk([single], headers, campaign_id))
        return results

    # Single lead with ambiguous / zeroed counters.
    biz, email, preview, _ = unresolved[0]
    logger.warning("Instantly did not upload %s (%s): %s", email, biz.name, data)
    if int(data.get("in_blocklist", 0) or 0) > 0:
        results[biz.pk] = LeadUploadResult("blocklisted", f"blocklisted in Instantly: {data}")
    elif int(data.get("invalid_email_count", 0) or 0) > 0 or int(data.get("incomplete_count", 0) or 0) > 0:
        results[biz.pk] = LeadUploadResult("invalid", f"rejected by Instantly: {data}")
    elif int(data.get("duplicated_leads", 0) or 0) > 0 or int(data.get("skipped_count", 0) or 0) > 0:
        _mark_business_uploaded(biz, preview, campaign_id=campaign_id)
        results[biz.pk] = LeadUploadResult("duplicate", f"already in Instantly: {data}")
    else:
        results[biz.pk] = LeadUploadResult("retry", f"unexpected Instantly response: {data}")
    return results


def _mark_business_uploaded(
    business,
    preview,
    *,
    lead_id: str = "",
    campaign_id: str = "",
) -> None:
    update_fields: list[str] = []
    if not business.instantly_added_at:
        business.instantly_added_at = timezone.now()
        update_fields.append("instantly_added_at")
    if lead_id and not getattr(business, "instantly_lead_id", ""):
        business.instantly_lead_id = lead_id[:100]
        update_fields.append("instantly_lead_id")
    if campaign_id and not getattr(business, "instantly_campaign_id", ""):
        business.instantly_campaign_id = campaign_id[:100]
        update_fields.append("instantly_campaign_id")
    if update_fields:
        update_fields.append("updated_at")
        business.save(update_fields=update_fields)
    _extend_preview_expiry(preview)


def _resolve_target_campaign(business, explicit_campaign_id: str | None) -> str:
    if explicit_campaign_id:
        return explicit_campaign_id
    default_campaign = (
        os.getenv("INSTANTLY_CAMPAIGN_ID")
        or getattr(settings, "INSTANTLY_CAMPAIGN_ID", "")
        or ""
    ).strip()
    has_site = bool(business.has_website and business.website)
    if not has_site:
        no_site_campaign = (
            os.getenv("INSTANTLY_NO_WEBSITE_CAMPAIGN_ID")
            or getattr(settings, "INSTANTLY_NO_WEBSITE_CAMPAIGN_ID", "")
            or ""
        ).strip()
        if no_site_campaign:
            return no_site_campaign
    return default_campaign


def add_leads_to_campaign(
    businesses: Iterable,
    require_preview: bool = True,
    campaign_id: str | None = None,
) -> dict[int, LeadUploadResult]:
    """
    Validate and upload a batch of Business leads to an Instantly campaign.

    Returns a dict mapping ``business.pk -> LeadUploadResult``.
    """
    biz_list = list(businesses)
    if not biz_list:
        return {}

    instantly_api_key = os.getenv("INSTANTLY_API_KEY") or getattr(settings, "INSTANTLY_API_KEY", None)
    if not instantly_api_key:
        detail = "INSTANTLY_API_KEY or INSTANTLY_CAMPAIGN_ID not configured"
        logger.error(detail)
        return {biz.pk: LeadUploadResult("retry", detail) for biz in biz_list}

    results: dict[int, LeadUploadResult] = {}
    ready_by_campaign: dict[str, list[tuple]] = defaultdict(list)
    seen_emails: set[str] = set()

    for business in biz_list:
        target_campaign = _resolve_target_campaign(business, campaign_id)
        if not target_campaign:
            detail = "INSTANTLY_API_KEY or INSTANTLY_CAMPAIGN_ID not configured"
            logger.error(detail)
            results[business.pk] = LeadUploadResult("retry", detail)
            continue

        if business.do_not_contact:
            results[business.pk] = LeadUploadResult(
                "blocklisted",
                f"do_not_contact ({business.do_not_contact_reason or 'opted out'})",
            )
            continue

        if business.instantly_added_at:
            preview = business.previews.defer("rendered_html").order_by("-created_at").first()
            _extend_preview_expiry(preview)
            results[business.pk] = LeadUploadResult("duplicate", "already added to Instantly")
            continue

        email = _clean_email(business.email)
        if not email:
            results[business.pk] = LeadUploadResult("invalid", f"invalid email: {business.email!r}")
            continue

        if email in seen_emails:
            results[business.pk] = LeadUploadResult("duplicate", f"duplicate email in batch: {email}")
            continue

        has_site = bool(business.has_website and business.website)
        if has_site and business.pagespeed_mobile_performance is None and business.audit_status != business.AUDIT_HTML_FAILED:
            results[business.pk] = LeadUploadResult("invalid", "missing mobile performance score")
            continue

        preview = None
        preview_url = ""
        if require_preview:
            preview, err = _ensure_usable_preview(business)
            if not preview:
                results[business.pk] = LeadUploadResult("no_preview", err)
                continue
            preview_url = preview.public_url

        seen_emails.add(email)
        ready_by_campaign[target_campaign].append(
            (business, email, preview, _build_lead_dict(business, email, preview_url))
        )

    if not ready_by_campaign:
        return results

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {instantly_api_key}",
    }

    for target_cid, ready in ready_by_campaign.items():
        for start in range(0, len(ready), BULK_CHUNK_SIZE):
            chunk = ready[start : start + BULK_CHUNK_SIZE]
            results.update(_upload_chunk(chunk, headers, target_cid))

    return results


def _resolve_instantly_lead_id(business) -> str:
    """Return the stored Instantly lead UUID or look it up by email."""
    lead_id = (getattr(business, "instantly_lead_id", "") or "").strip()
    if lead_id:
        return lead_id
    email = _clean_email(business.email)
    if not email:
        return ""
    source_campaign = (
        getattr(business, "instantly_campaign_id", "")
        or os.getenv("INSTANTLY_CAMPAIGN_ID")
        or getattr(settings, "INSTANTLY_CAMPAIGN_ID", "")
        or ""
    ).strip() or None
    data = instantly_leads_api.list_leads(campaign=source_campaign, search=email, limit=10)
    items = data.get("items", []) if isinstance(data, dict) else []
    for item in items:
        if isinstance(item, dict) and (item.get("email") or "").strip().lower() == email:
            found_id = str(item.get("id") or "").strip()
            if found_id:
                business.instantly_lead_id = found_id[:100]
                business.save(update_fields=["instantly_lead_id", "updated_at"])
                return found_id
    return ""


def advance_lead_on_preview_view(preview) -> dict:
    """Stop-on-view: skip Email 2 and move an un-replied prospect to Email 3.

    Uses ``INSTANTLY_VIEWED_SUBSEQUENCE_ID`` (preferred) or
    ``INSTANTLY_VIEWED_CAMPAIGN_ID``. Idempotent via ``Business.preview_viewed_at``.
    """
    from ..models import Business

    business = preview.business
    if business.do_not_contact:
        return {"status": "skipped", "reason": "do_not_contact"}
    if not business.instantly_added_at:
        return {"status": "skipped", "reason": "not_in_instantly"}

    now = timezone.now()
    claimed = Business.objects.filter(
        pk=business.pk,
        preview_viewed_at__isnull=True,
        do_not_contact=False,
    ).update(preview_viewed_at=now, updated_at=now)
    if not claimed:
        return {"status": "skipped", "reason": "already_handled"}

    no_site_campaign_id = (
        os.getenv("INSTANTLY_NO_WEBSITE_CAMPAIGN_ID")
        or getattr(settings, "INSTANTLY_NO_WEBSITE_CAMPAIGN_ID", "")
        or ""
    ).strip()
    is_no_site = (
        bool(no_site_campaign_id and getattr(business, "instantly_campaign_id", "") == no_site_campaign_id)
        or not (business.has_website and business.website)
    )
    subsequence_id = ""
    if is_no_site:
        subsequence_id = (
            os.getenv("INSTANTLY_NO_WEBSITE_VIEWED_SUBSEQUENCE_ID")
            or getattr(settings, "INSTANTLY_NO_WEBSITE_VIEWED_SUBSEQUENCE_ID", "")
            or ""
        ).strip()
    if not subsequence_id:
        subsequence_id = (
            os.getenv("INSTANTLY_VIEWED_SUBSEQUENCE_ID")
            or getattr(settings, "INSTANTLY_VIEWED_SUBSEQUENCE_ID", "")
            or ""
        ).strip()
    viewed_campaign_id = (
        os.getenv("INSTANTLY_VIEWED_CAMPAIGN_ID")
        or getattr(settings, "INSTANTLY_VIEWED_CAMPAIGN_ID", "")
        or ""
    ).strip()

    if not subsequence_id and not viewed_campaign_id:
        return {"status": "recorded", "reason": "no_viewed_target_configured"}

    api_key = os.getenv("INSTANTLY_API_KEY") or getattr(settings, "INSTANTLY_API_KEY", None)
    if not api_key:
        Business.objects.filter(pk=business.pk, preview_viewed_at=now).update(preview_viewed_at=None)
        return {"status": "retry", "reason": "INSTANTLY_API_KEY not configured"}

    try:
        lead_id = _resolve_instantly_lead_id(business)
        if not lead_id:
            return {"status": "skipped", "reason": "instantly_lead_id_not_found"}

        if subsequence_id:
            instantly_leads_api.move_lead_subsequence(id=lead_id, subsequence_id=subsequence_id)
            return {
                "status": "moved_subsequence",
                "lead_id": lead_id,
                "subsequence_id": subsequence_id,
            }

        source_campaign = (
            getattr(business, "instantly_campaign_id", "")
            or os.getenv("INSTANTLY_CAMPAIGN_ID")
            or getattr(settings, "INSTANTLY_CAMPAIGN_ID", "")
            or ""
        ).strip() or None
        instantly_leads_api.move_leads(
            ids=[lead_id],
            to_campaign_id=viewed_campaign_id,
            campaign=source_campaign,
        )
        return {
            "status": "moved_campaign",
            "lead_id": lead_id,
            "campaign_id": viewed_campaign_id,
        }
    except (InstantlyConfigError, InstantlyAPIError, requests.RequestException) as exc:
        logger.warning("Stop-on-view transition failed for %s: %s", business.name, exc)
        Business.objects.filter(pk=business.pk, preview_viewed_at=now).update(preview_viewed_at=None)
        return {"status": "retry", "reason": str(exc)}


def remove_lead_from_subsequence_on_opt_out(business, *, lead_id: str = "") -> bool:
    """Best-effort removal of an opted-out/replied lead from any active subsequence."""
    api_key = os.getenv("INSTANTLY_API_KEY") or getattr(settings, "INSTANTLY_API_KEY", None)
    if not api_key:
        return False
    target_lead_id = (lead_id or getattr(business, "instantly_lead_id", "") or "").strip()
    if not target_lead_id:
        return False
    try:
        instantly_leads_api.remove_lead_subsequence(id=target_lead_id)
        return True
    except (InstantlyConfigError, InstantlyAPIError, requests.RequestException) as exc:
        logger.info("remove_lead_subsequence skipped for %s: %s", target_lead_id, exc)
        return False


def add_lead_to_campaign(
    business,
    require_preview: bool = True,
    campaign_id: str | None = None,
) -> LeadUploadResult:
    """Upload a single Business lead to Instantly and return a structured LeadUploadResult."""
    return add_leads_to_campaign(
        [business],
        require_preview=require_preview,
        campaign_id=campaign_id,
    )[business.pk]
