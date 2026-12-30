"""Django Admin views and URL routing for the full Instantly.ai API v2 suite under ``/admin/leads/``."""

from __future__ import annotations

import json
import logging
import os
from collections import defaultdict
from typing import Any

from django.conf import settings
from django.contrib import admin
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import path
from django.views.decorators.http import require_POST

from .models import Business, OutreachQueue, WebsitePreview
from .services.email_flow_service import (
    MERGE_TAGS,
    apply_sequence_to_campaign,
    deploy_outreach_campaign,
    deploy_viewed_subsequence,
    get_email_steps,
    get_registered_address,
    render_merge_tags,
)
from .services.instantly import (
    OPERATIONS,
    InstantlyAPIError,
    InstantlyClient,
    InstantlyConfigError,
    accounts,
    analytics,
    campaigns,
    emails,
    invoke_operation,
    lead_lists,
    leads as instantly_leads_api,
    workspaces,
)
from .services.instantly_service import add_leads_to_campaign, build_lead_merge_variables

logger = logging.getLogger(__name__)

_URLS_HOOKED = False


def _instantly_nav_items(active: str) -> list[dict[str, str]]:
    """Shared navigation tabs for every Instantly admin page."""
    return [
        {"slug": "dashboard", "label": "Overview", "url": "/admin/leads/instantly/", "icon": "⚡"},
        {"slug": "email_flow", "label": "Email Flow", "url": "/admin/leads/instantly/email-flow/", "icon": "📬"},
        {"slug": "campaigns", "label": "Campaigns", "url": "/admin/leads/instantly/campaigns/", "icon": "📣"},
        {"slug": "leads", "label": "Leads", "url": "/admin/leads/instantly/leads/", "icon": "👥"},
        {"slug": "lead_lists", "label": "Lead Lists", "url": "/admin/leads/instantly/lead-lists/", "icon": "📋"},
        {"slug": "accounts", "label": "Accounts", "url": "/admin/leads/instantly/accounts/", "icon": "✉️"},
        {"slug": "subsequences", "label": "Subsequences", "url": "/admin/leads/instantly/subsequences/", "icon": "🔀"},
        {"slug": "emails", "label": "Unibox", "url": "/admin/leads/instantly/emails/", "icon": "📥"},
        {"slug": "analytics", "label": "Analytics", "url": "/admin/leads/instantly/analytics/", "icon": "📊"},
        {"slug": "organization", "label": "Tags & Blocklist", "url": "/admin/leads/instantly/organization/", "icon": "🏷️"},
        {"slug": "webhooks", "label": "Webhooks & Verify", "url": "/admin/leads/instantly/webhooks/", "icon": "🔗"},
        {"slug": "growth", "label": "SuperSearch & DFY", "url": "/admin/leads/instantly/growth/", "icon": "🚀"},
        {"slug": "workspace", "label": "Workspace", "url": "/admin/leads/instantly/workspace/", "icon": "⚙️"},
        {"slug": "explorer", "label": "API Explorer", "url": "/admin/leads/instantly/explorer/", "icon": "🧪"},
    ]


def _base_context(request: HttpRequest, title: str, active: str) -> dict[str, Any]:
    """Build common Django admin + Instantly Hub template context."""
    ctx = admin.site.each_context(request)
    api_key_configured = bool(os.getenv("INSTANTLY_API_KEY"))
    default_campaign_id = os.getenv("INSTANTLY_CAMPAIGN_ID", "")
    ctx.update(
        {
            "title": title,
            "active_tab": active,
            "instantly_nav": _instantly_nav_items(active),
            "api_key_configured": api_key_configured,
            "default_campaign_id": default_campaign_id,
            "total_operations": len(OPERATIONS),
        }
    )
    return ctx


def _safe_call(fn, *args, **kwargs) -> tuple[Any, str | None]:
    """Run an Instantly SDK call and return ``(data, error_message)``."""
    try:
        return fn(*args, **kwargs), None
    except InstantlyConfigError as exc:
        return None, str(exc)
    except InstantlyAPIError as exc:
        return None, exc.message
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected Instantly admin error")
        return None, str(exc)


def _local_lead_stats() -> dict[str, int]:
    """Summarize local Django leads pipeline counts for the admin hub."""
    unadded_qs = (
        Business.objects
        .filter(do_not_contact=False, instantly_added_at__isnull=True, email__isnull=False)
        .exclude(email="")
    )
    unadded_eligible = unadded_qs.filter(
        Q(is_outdated=True)
        | Q(has_website=False)
        | Q(website__isnull=True)
        | Q(website="")
        | Q(audit_status=Business.AUDIT_HTML_FAILED)
    ).count()
    return {
        "businesses_total": Business.objects.count(),
        "businesses_outdated": Business.objects.filter(is_outdated=True).count(),
        "businesses_with_email": Business.objects.filter(email__isnull=False).exclude(email="").count(),
        "businesses_uploaded": Business.objects.filter(instantly_added_at__isnull=False).count(),
        "businesses_unadded_email": unadded_qs.count(),
        "businesses_unadded_eligible": unadded_eligible,
        "queue_queued": OutreachQueue.objects.filter(status=OutreachQueue.STATUS_QUEUED).count(),
        "queue_sent": OutreachQueue.objects.filter(status=OutreachQueue.STATUS_SENT).count(),
        "previews_total": WebsitePreview.objects.count(),
    }


def instantly_dashboard_view(request: HttpRequest) -> HttpResponse:
    """Overview page at ``/admin/leads/instantly/``."""
    ctx = _base_context(request, "Instantly.ai API v2 Control Center", "dashboard")
    ctx["local_stats"] = _local_lead_stats()

    workspace_data, ws_err = _safe_call(workspaces.get_current_workspace)
    launched_data, _ = _safe_call(campaigns.count_launched_campaigns)
    unread_data, _ = _safe_call(emails.get_unread_count)
    campaign_list, camp_err = _safe_call(campaigns.list_campaigns, limit=8)
    overview_data, _ = _safe_call(analytics.get_campaign_analytics_overview)

    ctx.update(
        {
            "workspace_data": workspace_data,
            "workspace_error": ws_err,
            "launched_count": (launched_data or {}).get("count") if isinstance(launched_data, dict) else launched_data,
            "unread_count": (unread_data or {}).get("count") if isinstance(unread_data, dict) else unread_data,
            "recent_campaigns": (campaign_list or {}).get("items", []) if isinstance(campaign_list, dict) else [],
            "campaigns_error": camp_err,
            "overview_data": overview_data,
        }
    )
    return render(request, "admin/leads/instantly/dashboard.html", ctx)


def instantly_campaigns_view(request: HttpRequest) -> HttpResponse:
    """Campaigns list, creator, and quick actions at ``/admin/leads/instantly/campaigns/``."""
    ctx = _base_context(request, "Instantly Campaigns", "campaigns")
    search = request.GET.get("search", "").strip() or None
    status_raw = request.GET.get("status", "").strip()
    status_val = int(status_raw) if status_raw.isdigit() else None
    starting_after = request.GET.get("starting_after", "").strip() or None

    data, err = _safe_call(
        campaigns.list_campaigns,
        limit=25,
        search=search,
        status=status_val,
        starting_after=starting_after,
    )
    acct_data, _ = _safe_call(accounts.list_accounts, limit=100)
    ctx.update(
        {
            "campaigns_items": (data or {}).get("items", []) if isinstance(data, dict) else [],
            "next_starting_after": (data or {}).get("next_starting_after") if isinstance(data, dict) else None,
            "accounts_items": (acct_data or {}).get("items", []) if isinstance(acct_data, dict) else [],
            "api_error": err,
            "search": search or "",
            "status_filter": status_raw,
        }
    )
    return render(request, "admin/leads/instantly/campaigns.html", ctx)


def instantly_campaign_detail_view(request: HttpRequest, campaign_id: str) -> HttpResponse:
    """Single campaign editor, sequences, status, and analytics."""
    ctx = _base_context(request, f"Campaign {campaign_id}", "campaigns")
    campaign_data, err = _safe_call(campaigns.get_campaign, campaign_id)
    sending_status, _ = _safe_call(campaigns.get_campaign_sending_status, campaign_id, with_ai_summary=True)
    camp_analytics, _ = _safe_call(analytics.get_campaign_analytics, id=campaign_id)
    acct_data, _ = _safe_call(accounts.list_accounts, limit=100)

    ctx.update(
        {
            "campaign_id": campaign_id,
            "campaign": campaign_data or {},
            "campaign_json": json.dumps(campaign_data or {}, indent=2),
            "sending_status": sending_status,
            "sending_status_json": json.dumps(sending_status, indent=2) if sending_status else "",
            "campaign_analytics": camp_analytics,
            "accounts_items": (acct_data or {}).get("items", []) if isinstance(acct_data, dict) else [],
            "api_error": err,
        }
    )
    return render(request, "admin/leads/instantly/campaign_detail.html", ctx)


def instantly_leads_view(request: HttpRequest) -> HttpResponse:
    """Leads search, create, bulk add, update, move, merge, and CozyContent Business sync."""
    ctx = _base_context(request, "Instantly Leads Manager", "leads")
    campaign_filter = request.GET.get("campaign", "").strip() or None
    list_filter = request.GET.get("list_id", "").strip() or None
    search = request.GET.get("search", "").strip() or None
    starting_after = request.GET.get("starting_after", "").strip() or None

    leads_data, err = _safe_call(
        instantly_leads_api.list_leads,
        campaign=campaign_filter,
        list_id=list_filter,
        search=search,
        limit=25,
        starting_after=starting_after,
    )
    campaigns_data, _ = _safe_call(campaigns.list_campaigns, limit=100)
    lists_data, _ = _safe_call(lead_lists.list_lead_lists, limit=100)
    local_search = request.GET.get("local_search", "").strip()
    local_status = request.GET.get("local_status", "").strip()
    local_show = request.GET.get("local_show", "").strip().lower()
    local_page_raw = request.GET.get("local_page", "1").strip()

    base_local_qs = (
        Business.objects
        .filter(do_not_contact=False, email__isnull=False)
        .exclude(email="")
    )
    local_total_count = base_local_qs.count()
    local_ready_count = base_local_qs.filter(instantly_added_at__isnull=True).count()
    local_added_count = base_local_qs.filter(instantly_added_at__isnull=False).count()

    local_qs = base_local_qs
    if local_search:
        local_qs = local_qs.filter(
            Q(name__icontains=local_search)
            | Q(email__icontains=local_search)
            | Q(location__icontains=local_search)
            | Q(category__icontains=local_search)
        )
    if local_status == "ready":
        local_qs = local_qs.filter(instantly_added_at__isnull=True)
    elif local_status == "added":
        local_qs = local_qs.filter(instantly_added_at__isnull=False)
    elif local_status == "outdated":
        local_qs = local_qs.filter(is_outdated=True)
    elif local_status == "no_website":
        local_qs = local_qs.filter(Q(has_website=False) | Q(website__isnull=True) | Q(website=""))

    local_qs = local_qs.order_by("instantly_added_at", "-is_outdated", "-updated_at")
    local_filtered_count = local_qs.count()

    local_page_obj = None
    if local_show == "all":
        local_ready_businesses = list(local_qs)
    else:
        paginator = Paginator(local_qs, 100)
        local_page_obj = paginator.get_page(local_page_raw if local_page_raw.isdigit() else 1)
        local_ready_businesses = list(local_page_obj.object_list)

    ctx.update(
        {
            "leads_items": (leads_data or {}).get("items", []) if isinstance(leads_data, dict) else [],
            "next_starting_after": (leads_data or {}).get("next_starting_after") if isinstance(leads_data, dict) else None,
            "campaigns_items": (campaigns_data or {}).get("items", []) if isinstance(campaigns_data, dict) else [],
            "lead_lists_items": (lists_data or {}).get("items", []) if isinstance(lists_data, dict) else [],
            "local_businesses": local_ready_businesses,
            "local_page_obj": local_page_obj,
            "local_search": local_search,
            "local_status": local_status,
            "local_show": local_show,
            "local_total_count": local_total_count,
            "local_ready_count": local_ready_count,
            "local_added_count": local_added_count,
            "local_filtered_count": local_filtered_count,
            "api_error": err,
            "campaign_filter": campaign_filter or "",
            "list_filter": list_filter or "",
            "search": search or "",
        }
    )
    return render(request, "admin/leads/instantly/leads.html", ctx)


def instantly_lead_lists_view(request: HttpRequest) -> HttpResponse:
    """Lead Lists CRUD & verification stats."""
    ctx = _base_context(request, "Instantly Lead Lists", "lead_lists")
    search = request.GET.get("search", "").strip() or None
    lists_data, err = _safe_call(lead_lists.list_lead_lists, limit=50, search=search)
    ctx.update(
        {
            "lead_lists_items": (lists_data or {}).get("items", []) if isinstance(lists_data, dict) else [],
            "api_error": err,
            "search": search or "",
        }
    )
    return render(request, "admin/leads/instantly/lead_lists.html", ctx)


def instantly_accounts_view(request: HttpRequest) -> HttpResponse:
    """Sending email accounts, warmup controls, vitals, and mappings."""
    ctx = _base_context(request, "Instantly Email Accounts", "accounts")
    search = request.GET.get("search", "").strip() or None
    acct_data, err = _safe_call(accounts.list_accounts, limit=50, search=search)
    ctx.update(
        {
            "accounts_items": (acct_data or {}).get("items", []) if isinstance(acct_data, dict) else [],
            "api_error": err,
            "search": search or "",
        }
    )
    return render(request, "admin/leads/instantly/accounts.html", ctx)


def instantly_subsequences_view(request: HttpRequest) -> HttpResponse:
    """Campaign subsequences console."""
    ctx = _base_context(request, "Instantly Subsequences", "subsequences")
    campaigns_data, camp_err = _safe_call(campaigns.list_campaigns, limit=100)
    campaign_items = (campaigns_data or {}).get("items", []) if isinstance(campaigns_data, dict) else []
    parent_campaign = request.GET.get("parent_campaign", "").strip()
    if not parent_campaign and campaign_items:
        parent_campaign = campaign_items[0].get("id", "")

    sub_items = []
    sub_err = camp_err
    if parent_campaign:
        from .services.instantly import subsequences as sub_api
        sub_data, sub_err = _safe_call(sub_api.list_subsequences, parent_campaign, limit=50)
        sub_items = (sub_data or {}).get("items", []) if isinstance(sub_data, dict) else []

    ctx.update(
        {
            "campaigns_items": campaign_items,
            "parent_campaign": parent_campaign,
            "subsequences_items": sub_items,
            "api_error": sub_err,
        }
    )
    return render(request, "admin/leads/instantly/subsequences.html", ctx)


def instantly_emails_view(request: HttpRequest) -> HttpResponse:
    """Unibox emails viewer, reply, forward, and test email sender."""
    ctx = _base_context(request, "Instantly Unibox / Emails", "emails")
    search = request.GET.get("search", "").strip() or None
    campaign_id = request.GET.get("campaign_id", "").strip() or None
    unread_only = request.GET.get("is_unread") == "true"

    email_data, err = _safe_call(
        emails.list_emails,
        limit=25,
        search=search,
        campaign_id=campaign_id,
        is_unread=True if unread_only else None,
    )
    unread_data, _ = _safe_call(emails.get_unread_count)
    acct_data, _ = _safe_call(accounts.list_accounts, limit=100)
    camp_data, _ = _safe_call(campaigns.list_campaigns, limit=100)

    ctx.update(
        {
            "emails_items": (email_data or {}).get("items", []) if isinstance(email_data, dict) else [],
            "unread_count": (unread_data or {}).get("count") if isinstance(unread_data, dict) else unread_data,
            "accounts_items": (acct_data or {}).get("items", []) if isinstance(acct_data, dict) else [],
            "campaigns_items": (camp_data or {}).get("items", []) if isinstance(camp_data, dict) else [],
            "api_error": err,
            "search": search or "",
            "campaign_id": campaign_id or "",
            "unread_only": unread_only,
        }
    )
    return render(request, "admin/leads/instantly/emails.html", ctx)


def instantly_analytics_view(request: HttpRequest) -> HttpResponse:
    """Campaign analytics, daily breakdown, account analytics, and inbox placement."""
    ctx = _base_context(request, "Instantly Analytics & Deliverability", "analytics")
    campaign_id = request.GET.get("campaign_id", "").strip() or None
    start_date = request.GET.get("start_date", "").strip() or None
    end_date = request.GET.get("end_date", "").strip() or None

    overview_data, err = _safe_call(
        analytics.get_campaign_analytics_overview,
        id=campaign_id,
        start_date=start_date,
        end_date=end_date,
    )
    camp_analytics, _ = _safe_call(
        analytics.get_campaign_analytics,
        id=campaign_id,
        start_date=start_date,
        end_date=end_date,
    )
    daily_data, _ = _safe_call(
        analytics.get_campaign_daily_analytics,
        campaign_id=campaign_id,
        start_date=start_date,
        end_date=end_date,
    )
    campaigns_data, _ = _safe_call(campaigns.list_campaigns, limit=100)

    from .services.instantly import inbox_placement
    placement_tests, _ = _safe_call(inbox_placement.list_inbox_placement_tests, limit=25)

    ctx.update(
        {
            "overview_data": overview_data,
            "campaign_analytics_items": camp_analytics if isinstance(camp_analytics, list) else ([camp_analytics] if camp_analytics else []),
            "daily_items": daily_data if isinstance(daily_data, list) else (daily_data or {}).get("items", []) if isinstance(daily_data, dict) else [],
            "campaigns_items": (campaigns_data or {}).get("items", []) if isinstance(campaigns_data, dict) else [],
            "placement_tests": (placement_tests or {}).get("items", []) if isinstance(placement_tests, dict) else [],
            "campaign_id": campaign_id or "",
            "start_date": start_date or "",
            "end_date": end_date or "",
            "api_error": err,
        }
    )
    return render(request, "admin/leads/instantly/analytics.html", ctx)


def instantly_organization_view(request: HttpRequest) -> HttpResponse:
    """Lead labels, custom tags, and blocklist manager."""
    ctx = _base_context(request, "Lead Labels, Tags & Blocklist", "organization")
    from .services.instantly import block_list, custom_tags, lead_labels

    labels_data, err = _safe_call(lead_labels.list_lead_labels, limit=50)
    tags_data, _ = _safe_call(custom_tags.list_custom_tags, limit=50)
    block_data, _ = _safe_call(block_list.list_block_list_entries, limit=50)

    ctx.update(
        {
            "lead_labels_items": (labels_data or {}).get("items", []) if isinstance(labels_data, dict) else [],
            "custom_tags_items": (tags_data or {}).get("items", []) if isinstance(tags_data, dict) else [],
            "block_list_items": (block_data or {}).get("items", []) if isinstance(block_data, dict) else [],
            "api_error": err,
        }
    )
    return render(request, "admin/leads/instantly/organization.html", ctx)


def instantly_webhooks_view(request: HttpRequest) -> HttpResponse:
    """Webhooks & email verification view."""
    ctx = _base_context(request, "Webhooks & Email Verification", "webhooks")
    from .services.instantly import webhooks

    hooks_data, err = _safe_call(webhooks.list_webhooks, limit=50)
    event_types_data, _ = _safe_call(webhooks.list_webhook_event_types)
    aggregates_data, _ = _safe_call(webhooks.get_webhook_aggregates)

    ctx.update(
        {
            "webhooks_items": (hooks_data or {}).get("items", []) if isinstance(hooks_data, dict) else [],
            "event_types": event_types_data if isinstance(event_types_data, list) else (event_types_data or {}).get("event_types", []) if isinstance(event_types_data, dict) else [],
            "aggregates": aggregates_data,
            "api_error": err,
        }
    )
    return render(request, "admin/leads/instantly/webhooks.html", ctx)


def instantly_growth_view(request: HttpRequest) -> HttpResponse:
    """SuperSearch Enrichment & DFY Email Account Orders."""
    ctx = _base_context(request, "SuperSearch & DFY Orders", "growth")
    from .services.instantly import dfy_orders

    orders_data, err = _safe_call(dfy_orders.list_dfy_orders, limit=25)
    dfy_accts, _ = _safe_call(dfy_orders.list_dfy_order_accounts, limit=25)
    campaigns_data, _ = _safe_call(campaigns.list_campaigns, limit=100)
    lists_data, _ = _safe_call(lead_lists.list_lead_lists, limit=100)

    ctx.update(
        {
            "dfy_orders_items": (orders_data or {}).get("items", []) if isinstance(orders_data, dict) else [],
            "dfy_accounts_items": (dfy_accts or {}).get("items", []) if isinstance(dfy_accts, dict) else [],
            "campaigns_items": (campaigns_data or {}).get("items", []) if isinstance(campaigns_data, dict) else [],
            "lead_lists_items": (lists_data or {}).get("items", []) if isinstance(lists_data, dict) else [],
            "api_error": err,
        }
    )
    return render(request, "admin/leads/instantly/growth.html", ctx)


def instantly_workspace_view(request: HttpRequest) -> HttpResponse:
    """Workspace settings, members, API keys, background jobs, and audit logs."""
    ctx = _base_context(request, "Workspace, API Keys & Audit Logs", "workspace")
    from .services.instantly import workspace_admin

    ws_data, err = _safe_call(workspaces.get_current_workspace)
    members_data, _ = _safe_call(workspaces.list_workspace_members, limit=50)
    keys_data, _ = _safe_call(workspace_admin.list_api_keys, limit=25)
    jobs_data, _ = _safe_call(workspace_admin.list_background_jobs, limit=25)
    logs_data, _ = _safe_call(workspace_admin.list_audit_logs, limit=25)

    ctx.update(
        {
            "workspace_data": ws_data,
            "workspace_json": json.dumps(ws_data, indent=2) if ws_data else "",
            "members_items": (members_data or {}).get("items", []) if isinstance(members_data, dict) else [],
            "api_keys_items": (keys_data or {}).get("items", []) if isinstance(keys_data, dict) else [],
            "jobs_items": (jobs_data or {}).get("items", []) if isinstance(jobs_data, dict) else [],
            "audit_logs_items": (logs_data or {}).get("items", []) if isinstance(logs_data, dict) else [],
            "api_error": err,
        }
    )
    return render(request, "admin/leads/instantly/workspace.html", ctx)


def instantly_explorer_view(request: HttpRequest) -> HttpResponse:
    """Interactive API v2 Explorer covering all 142 modular operation files."""
    ctx = _base_context(request, "Instantly API v2 Explorer", "explorer")
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    samples_map: dict[str, dict[str, Any]] = {}
    for spec in OPERATIONS.values():
        samples_map[spec.key] = spec.sample_args
        grouped[spec.category].append(
            {
                "key": spec.key,
                "method": spec.method,
                "path": spec.path,
                "summary": spec.summary,
            }
        )
    ctx["grouped_operations"] = dict(grouped)
    ctx["samples_map"] = samples_map
    return render(request, "admin/leads/instantly/explorer.html", ctx)


@require_POST
def instantly_api_execute_view(request: HttpRequest) -> JsonResponse:
    """Execute any registered Instantly API v2 operation from the admin UI."""
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, ValueError):
        return JsonResponse({"ok": False, "error": "Invalid JSON body"}, status=400)

    operation_key = (body.get("operation") or "").strip()
    params = body.get("params") or {}
    workspace_id = (body.get("workspace_id") or "").strip() or None

    if not operation_key:
        return JsonResponse({"ok": False, "error": "Missing 'operation' field"}, status=400)
    if not isinstance(params, dict):
        return JsonResponse({"ok": False, "error": "'params' must be a JSON object"}, status=400)

    client = InstantlyClient(workspace_id=workspace_id) if workspace_id else None

    try:
        result = invoke_operation(operation_key, params, client=client)
        _clear_local_status_if_deleted(operation_key, params)
        return JsonResponse({"ok": True, "operation": operation_key, "data": result})
    except KeyError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=404)
    except TypeError as exc:
        return JsonResponse({"ok": False, "error": f"Invalid parameters: {exc}"}, status=400)
    except InstantlyConfigError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)
    except InstantlyAPIError as exc:
        return JsonResponse(
            {
                "ok": False,
                "error": exc.message,
                "status_code": exc.status_code,
                "details": exc.payload,
            },
            status=exc.status_code or 502,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Instantly API execute failed for %s", operation_key)
        return JsonResponse({"ok": False, "error": str(exc)}, status=500)


def _clear_local_status_if_deleted(operation_key: str, params: dict[str, Any]) -> None:
    """Keep local ``instantly_added_at`` in sync when leads are deleted via this admin UI."""
    deleted_ids: list[str] = []
    if operation_key == "leads.delete":
        lead_id = str(params.get("lead_id") or "").strip()
        if lead_id:
            deleted_ids.append(lead_id)
    elif operation_key == "leads.bulk_delete":
        raw_ids = params.get("ids") or []
        if isinstance(raw_ids, list):
            deleted_ids.extend(str(i).strip() for i in raw_ids if str(i).strip())
    if deleted_ids:
        Business.objects.filter(instantly_lead_id__in=deleted_ids).update(
            instantly_added_at=None,
            instantly_lead_id="",
            instantly_campaign_id="",
        )


@require_POST
def instantly_sync_leads_view(request: HttpRequest) -> JsonResponse:
    """Two-way sync local Business ``instantly_added_at`` flags with live Instantly campaigns."""
    from .tasks import reconcile_instantly_leads

    try:
        result = reconcile_instantly_leads(include_all_campaigns=True, clear_missing=True)
        return JsonResponse({"ok": True, "data": result})
    except InstantlyConfigError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)
    except InstantlyAPIError as exc:
        return JsonResponse(
            {"ok": False, "error": exc.message, "status_code": exc.status_code, "details": exc.payload},
            status=exc.status_code or 502,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Instantly lead sync failed")
        return JsonResponse({"ok": False, "error": str(exc)}, status=500)


@require_POST
def instantly_push_businesses_view(request: HttpRequest) -> JsonResponse:
    """Push selected local CozyContent Business records to a chosen Instantly campaign."""
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, ValueError):
        return JsonResponse({"ok": False, "error": "Invalid JSON body"}, status=400)

    business_ids = body.get("business_ids") or []
    campaign_id = (body.get("campaign_id") or "").strip() or None
    require_preview = bool(body.get("require_preview", True))

    if not isinstance(business_ids, list) or not business_ids:
        return JsonResponse({"ok": False, "error": "Select at least one business."}, status=400)

    try:
        clean_ids = list(dict.fromkeys(int(pk) for pk in business_ids))
    except (TypeError, ValueError):
        return JsonResponse({"ok": False, "error": "Invalid business ID list."}, status=400)

    if len(clean_ids) > 100:
        return JsonResponse(
            {"ok": False, "error": "Maximum 100 businesses can be pushed per request."},
            status=400,
        )

    businesses = list(Business.objects.filter(pk__in=clean_ids))
    if not businesses:
        return JsonResponse({"ok": False, "error": "No matching businesses found."}, status=404)

    results = add_leads_to_campaign(
        businesses,
        require_preview=require_preview,
        campaign_id=campaign_id,
    )
    serialized = {
        str(pk): {
            "status": res.status,
            "detail": res.detail,
            "sent_equivalent": res.is_sent_equivalent,
        }
        for pk, res in results.items()
    }
    return JsonResponse({"ok": True, "results": serialized})


def instantly_email_flow_view(request: HttpRequest) -> HttpResponse:
    """Preview and deploy the 4-step /leads/ email flow & stop-on-view subsequence."""
    ctx = _base_context(request, "4-Step Outreach Email Flow", "email_flow")
    segment = request.GET.get("segment", "website").strip()
    if segment not in ("website", "no_website", "unified"):
        segment = "website"

    biz_id = request.GET.get("business_id", "").strip()
    sample_biz = None
    if biz_id.isdigit():
        sample_biz = Business.objects.filter(pk=int(biz_id)).first()
    if sample_biz is None:
        if segment == "no_website":
            sample_biz = Business.objects.filter(has_website=False).order_by("-updated_at").first()
        else:
            sample_biz = (
                Business.objects.filter(is_outdated=True).order_by("-updated_at").first()
                or Business.objects.order_by("-updated_at").first()
            )

    if sample_biz is not None:
        preview = sample_biz.previews.defer("rendered_html").order_by("-created_at").first()
        preview_url = (
            preview.public_url
            if preview
            else f"{getattr(settings, 'PREVIEW_BASE_URL', 'https://preview.cosycontent.com').rstrip('/')}/sample-preview"
        )
        sample_vars = build_lead_merge_variables(sample_biz, preview_url)
    else:
        sample_vars = {
            "first_name": "Dave",
            "business_name": "Luton Plumbing & Heating",
            "trade": "plumber",
            "town": "Luton",
            "preview_url": "https://preview.cosycontent.com/luton-plumbing-heating-luton",
            "issue": (
                "I couldn't find a website for Luton Plumbing & Heating"
                if segment == "no_website"
                else "doesn't load properly on a phone"
            ),
            "opening_line": (
                "I was looking at plumbers in Luton and I couldn't find a website for Luton Plumbing & Heating."
                if segment == "no_website"
                else "I was looking at plumbers in Luton and noticed Luton Plumbing & Heating's website doesn't load properly on a phone."
            ),
        }

    steps = get_email_steps(segment=segment)  # type: ignore[arg-type]
    rendered_steps = []
    for step in steps:
        rendered_subjects = [render_merge_tags(s, sample_vars) for s in step.subjects]
        rendered_body = render_merge_tags(step.full_text, sample_vars)
        rendered_steps.append(
            {
                "step_number": step.step_number,
                "day": step.day,
                "delay_days": step.delay_days,
                "purpose": step.purpose,
                "raw_subjects": step.subjects,
                "rendered_subjects": rendered_subjects,
                "raw_body": step.full_text,
                "rendered_body": rendered_body,
                "word_count": len(render_merge_tags(step.body_core, sample_vars).split()),
            }
        )

    camp_data, camp_err = _safe_call(campaigns.list_campaigns, limit=100)
    acct_data, _ = _safe_call(accounts.list_accounts, limit=100)
    recent_businesses = list(Business.objects.order_by("-is_outdated", "-updated_at")[:30])

    flow_config = {
        "outreach_enabled": bool(getattr(settings, "OUTREACH_ENABLED", False)),
        "campaign_id": (os.getenv("INSTANTLY_CAMPAIGN_ID") or getattr(settings, "INSTANTLY_CAMPAIGN_ID", "") or "").strip(),
        "no_website_campaign_id": (os.getenv("INSTANTLY_NO_WEBSITE_CAMPAIGN_ID") or getattr(settings, "INSTANTLY_NO_WEBSITE_CAMPAIGN_ID", "") or "").strip(),
        "viewed_subsequence_id": (os.getenv("INSTANTLY_VIEWED_SUBSEQUENCE_ID") or getattr(settings, "INSTANTLY_VIEWED_SUBSEQUENCE_ID", "") or "").strip(),
        "no_website_viewed_subsequence_id": (os.getenv("INSTANTLY_NO_WEBSITE_VIEWED_SUBSEQUENCE_ID") or getattr(settings, "INSTANTLY_NO_WEBSITE_VIEWED_SUBSEQUENCE_ID", "") or "").strip(),
        "viewed_campaign_id": (os.getenv("INSTANTLY_VIEWED_CAMPAIGN_ID") or getattr(settings, "INSTANTLY_VIEWED_CAMPAIGN_ID", "") or "").strip(),
        "webhook_secret_set": bool(getattr(settings, "INSTANTLY_WEBHOOK_SECRET", "")),
        "registered_address": get_registered_address(),
    }

    ctx.update(
        {
            "segment": segment,
            "merge_tags": MERGE_TAGS,
            "sample_vars": sample_vars,
            "sample_business": sample_biz,
            "recent_businesses": recent_businesses,
            "rendered_steps": rendered_steps,
            "flow_config": flow_config,
            "campaigns_items": (camp_data or {}).get("items", []) if isinstance(camp_data, dict) else [],
            "accounts_items": (acct_data or {}).get("items", []) if isinstance(acct_data, dict) else [],
            "api_error": camp_err,
        }
    )
    return render(request, "admin/leads/instantly/email_flow.html", ctx)


@require_POST
def instantly_deploy_email_flow_view(request: HttpRequest) -> JsonResponse:
    """Create or update an Instantly campaign / stop-on-view subsequence with the 4-step flow."""
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, ValueError):
        return JsonResponse({"ok": False, "error": "Invalid JSON body"}, status=400)

    mode = (body.get("mode") or "create").strip()
    segment = (body.get("segment") or "website").strip()
    if segment not in ("website", "no_website", "unified"):
        segment = "website"

    try:
        if mode == "create":
            name = (body.get("name") or "").strip() or f"Cosy Content 4-Step ({segment})"
            email_list = body.get("email_list") or None
            daily_limit = body.get("daily_limit")
            create_subseq = bool(body.get("create_viewed_subsequence", True))
            data = deploy_outreach_campaign(
                name,
                segment=segment,  # type: ignore[arg-type]
                email_list=email_list,
                daily_limit=int(daily_limit) if daily_limit else None,
                create_viewed_subsequence=create_subseq,
            )
            return JsonResponse({"ok": True, "mode": mode, "data": data})

        campaign_id = (body.get("campaign_id") or "").strip()
        if not campaign_id:
            return JsonResponse({"ok": False, "error": "Missing campaign_id"}, status=400)

        if mode == "apply":
            data = apply_sequence_to_campaign(campaign_id, segment=segment)  # type: ignore[arg-type]
            return JsonResponse({"ok": True, "mode": mode, "data": data})

        if mode == "create_subsequence":
            sub_name = (body.get("name") or "").strip() or "Preview Viewed — Skip to Email 3"
            data = deploy_viewed_subsequence(
                campaign_id,
                name=sub_name,
                segment=segment,  # type: ignore[arg-type]
            )
            return JsonResponse({"ok": True, "mode": mode, "data": data})

        return JsonResponse({"ok": False, "error": f"Unknown mode: {mode}"}, status=400)
    except InstantlyConfigError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)
    except InstantlyAPIError as exc:
        return JsonResponse(
            {"ok": False, "error": exc.message, "status_code": exc.status_code, "details": exc.payload},
            status=exc.status_code or 502,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Email flow deployment failed")
        return JsonResponse({"ok": False, "error": str(exc)}, status=500)


def get_instantly_admin_urls() -> list:
    """Return URL patterns mounted under ``/admin/leads/instantly/``."""
    return [
        path("leads/instantly/", admin.site.admin_view(instantly_dashboard_view), name="instantly-dashboard"),
        path("leads/instantly/email-flow/", admin.site.admin_view(instantly_email_flow_view), name="instantly-email-flow"),
        path("leads/instantly/campaigns/", admin.site.admin_view(instantly_campaigns_view), name="instantly-campaigns"),
        path("leads/instantly/campaigns/<str:campaign_id>/", admin.site.admin_view(instantly_campaign_detail_view), name="instantly-campaign-detail"),
        path("leads/instantly/leads/", admin.site.admin_view(instantly_leads_view), name="instantly-leads"),
        path("leads/instantly/lead-lists/", admin.site.admin_view(instantly_lead_lists_view), name="instantly-lead-lists"),
        path("leads/instantly/accounts/", admin.site.admin_view(instantly_accounts_view), name="instantly-accounts"),
        path("leads/instantly/subsequences/", admin.site.admin_view(instantly_subsequences_view), name="instantly-subsequences"),
        path("leads/instantly/emails/", admin.site.admin_view(instantly_emails_view), name="instantly-emails"),
        path("leads/instantly/analytics/", admin.site.admin_view(instantly_analytics_view), name="instantly-analytics"),
        path("leads/instantly/organization/", admin.site.admin_view(instantly_organization_view), name="instantly-organization"),
        path("leads/instantly/webhooks/", admin.site.admin_view(instantly_webhooks_view), name="instantly-webhooks"),
        path("leads/instantly/growth/", admin.site.admin_view(instantly_growth_view), name="instantly-growth"),
        path("leads/instantly/workspace/", admin.site.admin_view(instantly_workspace_view), name="instantly-workspace"),
        path("leads/instantly/explorer/", admin.site.admin_view(instantly_explorer_view), name="instantly-explorer"),
        path("leads/instantly/api/execute/", admin.site.admin_view(instantly_api_execute_view), name="instantly-api-execute"),
        path("leads/instantly/api/push-businesses/", admin.site.admin_view(instantly_push_businesses_view), name="instantly-push-businesses"),
        path("leads/instantly/api/sync-leads/", admin.site.admin_view(instantly_sync_leads_view), name="instantly-sync-leads"),
        path("leads/instantly/api/deploy-email-flow/", admin.site.admin_view(instantly_deploy_email_flow_view), name="instantly-deploy-email-flow"),
    ]


def register_instantly_admin_urls() -> None:
    """Idempotently prepend Instantly Hub routes to Django's default ``admin.site``."""
    global _URLS_HOOKED  # noqa: PLW0603
    if _URLS_HOOKED:
        return
    original_get_urls = admin.site.get_urls

    def get_urls_with_instantly():
        return get_instantly_admin_urls() + original_get_urls()

    admin.site.get_urls = get_urls_with_instantly
    _URLS_HOOKED = True
