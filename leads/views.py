"""Public-facing views for hosted website previews.

Served from ``preview.cosycontent.com/<slug>``. Each preview's HTML is baked at
generation time, so a request is a single indexed lookup + return — fast by
design. An ``X-Robots-Tag: noindex`` header is added on top of the in-page
meta tag so the page is never indexed by search engines (spec).
"""

import hmac
import json
import logging
import re

from django.conf import settings
from django.db.models import F
from django.http import (
    HttpResponse,
    HttpResponseForbidden,
    HttpResponseGone,
    HttpResponseNotFound,
    JsonResponse,
)
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import Business, OutreachQueue, WebsitePreview
from .services.instantly_service import remove_lead_from_subsequence_on_opt_out

logger = logging.getLogger(__name__)

_BOT_UA_RE = re.compile(
    r"(bot|crawler|spider|slurp|facebookexternalhit|whatsapp|slackbot|linkedinbot|"
    r"twitterbot|discordbot|applebot|curl|wget|python-requests|httpx|go-http-client|"
    r"headless|lighthouse|pagespeed|safelinks|mimecast|barracuda|proofpoint|urlscan|"
    r"virustotal|prerender)",
    re.I,
)

OPT_OUT_WEBHOOK_EVENTS = {
    "lead_unsubscribed",
    "unsubscribed",
    "email_bounced",
    "bounced",
    "reply_received",
    "auto_reply_received",
    "lead_not_interested",
}

_EXPIRED_HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="robots" content="noindex,nofollow">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Preview expired</title>
<style>body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;display:grid;
place-items:center;min-height:100vh;margin:0;background:#f8fafc;color:#0f172a;text-align:center;padding:24px}
a{color:#0b6bcb}</style></head><body><div><h1>This preview has expired</h1>
<p>This demo website is no longer available.</p>
<p><a href="https://cosycontent.com">Visit Cosy Content →</a></p></div></body></html>"""


def _is_real_prospect_view(request) -> bool:
    """Ignore staff previews, link prefetchers, and automated scanners."""
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and user.is_staff:
        return False
    if (
        request.headers.get("Sec-Purpose", "").lower() == "prefetch"
        or request.headers.get("Purpose", "").lower() == "prefetch"
    ):
        return False
    ua = request.headers.get("User-Agent", "")
    if ua and _BOT_UA_RE.search(ua):
        return False
    return True


@require_GET
def preview_detail(request, slug):
    try:
        preview = WebsitePreview.objects.select_related("business").get(slug=slug)
    except WebsitePreview.DoesNotExist:
        resp = HttpResponseNotFound(_EXPIRED_HTML)
        resp["X-Robots-Tag"] = "noindex, nofollow"
        return resp

    if preview.is_expired:
        resp = HttpResponseGone(_EXPIRED_HTML)
        resp["X-Robots-Tag"] = "noindex, nofollow"
        return resp

    # Count the view without racing (atomic F() update, skips auto_now).
    WebsitePreview.objects.filter(pk=preview.pk).update(view_count=F("view_count") + 1)

    if _is_real_prospect_view(request):
        if preview.first_viewed_at is None:
            WebsitePreview.objects.filter(
                pk=preview.pk,
                first_viewed_at__isnull=True,
            ).update(first_viewed_at=timezone.now())
        biz = preview.business
        if biz.instantly_added_at and not biz.do_not_contact and not biz.preview_viewed_at:
            from .tasks import handle_preview_viewed

            try:
                handle_preview_viewed.delay(preview.pk)
            except Exception:  # noqa: BLE001 — never fail the prospect's preview load
                logger.exception("Failed to enqueue handle_preview_viewed for preview %s", preview.pk)

    resp = HttpResponse(preview.rendered_html)
    resp["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    resp["Cache-Control"] = "public, max-age=300"
    return resp


@require_GET
def preview_samples_index(request):
    from django.conf import settings
    if not settings.DEBUG:
        return HttpResponseNotFound()
        
    from .preview_content import TRADE_CONTENT
    links = [f'<li><a href="{cat}/">{cat}</a></li>' for cat in TRADE_CONTENT]
    html = f"<h1>Preview samples</h1><ul>{''.join(links)}</ul>"
    return HttpResponse(html)


@require_GET
def preview_sample(request, category):
    from django.conf import settings
    if not settings.DEBUG:
        return HttpResponseNotFound()
        
    from types import SimpleNamespace
    from django.template.loader import render_to_string
    from . import preview_content
    from .services.preview_service import _build_context
    
    if category not in preview_content.TRADE_CONTENT:
        return HttpResponseNotFound("Category not found")
        
    primary, accent = preview_content.default_palette(category)
    colors = SimpleNamespace(primary=primary, accent=accent, source="sample")
    biz = SimpleNamespace(
        name=f"Luton {preview_content.trade_noun(category).title()}s",
        phone="01582 123 456",
        location="Luton",
        category=category,
        rating=4.9,
        reviews=137,
        website="",
    )
    
    # Let _build_context use the local static path so un-deployed images load
    ctx = _build_context(biz, colors, f"sample-{category}", asset_base="/static/")
    template = preview_content.content_for(category)["template"]
    html = render_to_string(f"previews/{template}.html", ctx)
    
    return HttpResponse(html)


def _extract_webhook_token(request) -> str:
    header_token = request.headers.get("X-Webhook-Secret", "").strip()
    if header_token:
        return header_token
    auth_header = request.headers.get("Authorization", "").strip()
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return request.GET.get("secret", "").strip()


@csrf_exempt
@require_POST
def instantly_webhook(request):
    """Receive Instantly v2 webhook events (unsubscribe, bounce, reply) and sync opt-outs."""
    expected_secret = getattr(settings, "INSTANTLY_WEBHOOK_SECRET", "") or ""
    if expected_secret:
        provided = _extract_webhook_token(request)
        if not provided or not hmac.compare_digest(provided, expected_secret):
            return HttpResponseForbidden("Invalid webhook secret")
    elif not settings.DEBUG:
        logger.error("INSTANTLY_WEBHOOK_SECRET is not configured in production")
        return HttpResponseForbidden("Webhook secret not configured")

    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, ValueError):
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    events = payload if isinstance(payload, list) else [payload]
    if len(events) > 500:
        return JsonResponse({"error": "Too many events in single webhook batch (max 500)"}, status=400)
    now = timezone.now()
    processed = 0
    updated_businesses = 0

    for event in events:
        if not isinstance(event, dict):
            continue
        event_type = (event.get("event_type") or event.get("event") or "").strip().lower()
        email = (event.get("lead_email") or event.get("email") or "").strip().lower()
        if not event_type or not email:
            continue

        processed += 1
        if event_type not in OPT_OUT_WEBHOOK_EVENTS:
            continue

        matched = Business.objects.filter(email__iexact=email)
        matched_ids = list(matched.values_list("pk", flat=True))
        count = matched.update(
            do_not_contact=True,
            do_not_contact_reason=event_type[:100],
            do_not_contact_at=now,
            updated_at=now,
        )
        updated_businesses += count

        if count:
            OutreachQueue.objects.filter(
                business_id__in=matched_ids,
                status=OutreachQueue.STATUS_QUEUED,
            ).update(
                status=OutreachQueue.STATUS_SKIPPED,
                reason=f"Instantly webhook: {event_type}"[:255],
                updated_at=now,
            )
            event_lead_id = str(event.get("lead_id") or event.get("id") or "").strip()
            for biz in Business.objects.filter(pk__in=matched_ids):
                if biz.preview_viewed_at or event.get("subsequence_id"):
                    remove_lead_from_subsequence_on_opt_out(biz, lead_id=event_lead_id)
            logger.info(
                "Marked %d business(es) for %s as do_not_contact (%s)",
                count, email, event_type,
            )

    return JsonResponse({
        "ok": True,
        "processed": processed,
        "updated_businesses": updated_businesses,
    })
