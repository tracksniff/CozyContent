import logging
import os
import re
import time
from dataclasses import dataclass
from datetime import timedelta
from typing import Iterable, Literal

import requests
from django.conf import settings
from django.utils import timezone

from .preview_service import build_preview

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


def _build_lead_dict(business, email: str, preview_url: str) -> dict:
    category_name = dict(business.CATEGORY_CHOICES).get(business.category, "business").lower()
    mobile_perf = str(int(business.pagespeed_mobile_performance))
    return {
        "email": email,
        "company_name": business.name,
        "website": business.website or "",
        "custom_variables": {
            "category": category_name,
            "mobile_performance": mobile_perf,
            "preview_url": preview_url,
            "location": business.location or "",
        },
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

    created_indices: set[int] = set()
    created_emails: set[str] = set()
    if isinstance(created_leads, list):
        for entry in created_leads:
            if isinstance(entry, dict):
                if isinstance(entry.get("index"), int):
                    created_indices.add(entry["index"])
                if entry.get("email"):
                    created_emails.add(str(entry["email"]).strip().lower())
    elif uploaded_count == len(chunk_items) and uploaded_count > 0:
        created_indices = set(range(len(chunk_items)))

    results: dict[int, LeadUploadResult] = {}
    unresolved: list[tuple] = []

    for idx, item in enumerate(chunk_items):
        biz, email, preview, _ = item
        if idx in created_indices or email in created_emails:
            _mark_business_uploaded(biz, preview)
            results[biz.pk] = LeadUploadResult("uploaded", "uploaded to Instantly")
        else:
            unresolved.append(item)

    if not unresolved:
        return results

    bucket = _classify_non_uploaded(data)
    if bucket is not None:
        for biz, email, preview, _ in unresolved:
            if bucket == "duplicate":
                _mark_business_uploaded(biz, preview)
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
        _mark_business_uploaded(biz, preview)
        results[biz.pk] = LeadUploadResult("duplicate", f"already in Instantly: {data}")
    else:
        results[biz.pk] = LeadUploadResult("retry", f"unexpected Instantly response: {data}")
    return results


def _mark_business_uploaded(business, preview) -> None:
    if not business.instantly_added_at:
        business.instantly_added_at = timezone.now()
        business.save(update_fields=["instantly_added_at", "updated_at"])
    _extend_preview_expiry(preview)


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
    target_campaign_id = (
        campaign_id
        or os.getenv("INSTANTLY_CAMPAIGN_ID")
        or getattr(settings, "INSTANTLY_CAMPAIGN_ID", None)
    )
    if not instantly_api_key or not target_campaign_id:
        detail = "INSTANTLY_API_KEY or INSTANTLY_CAMPAIGN_ID not configured"
        logger.error(detail)
        return {biz.pk: LeadUploadResult("retry", detail) for biz in biz_list}

    results: dict[int, LeadUploadResult] = {}
    ready: list[tuple] = []
    seen_emails: set[str] = set()

    for business in biz_list:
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

        if business.pagespeed_mobile_performance is None:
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
        ready.append((business, email, preview, _build_lead_dict(business, email, preview_url)))

    if not ready:
        return results

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {instantly_api_key}",
    }

    for start in range(0, len(ready), BULK_CHUNK_SIZE):
        chunk = ready[start : start + BULK_CHUNK_SIZE]
        results.update(_upload_chunk(chunk, headers, target_campaign_id))

    return results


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
