"""Central operation registry for every Instantly API v2 operation module."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from . import (
    accounts,
    analytics,
    block_list,
    campaigns,
    custom_tags,
    dfy_orders,
    email_verification,
    emails,
    inbox_placement,
    lead_labels,
    lead_lists,
    leads,
    subsequences,
    supersearch,
    webhooks,
    workspace_admin,
    workspaces,
)


@dataclass(frozen=True)
class OperationSpec:
    key: str
    category: str
    method: str
    path: str
    summary: str
    fn: Callable[..., Any]
    sample_args: dict[str, Any]


def _build_registry() -> dict[str, OperationSpec]:
    specs = [
        # --- Campaigns ---
        OperationSpec(
            "campaigns.list", "Campaigns", "GET", "/api/v2/campaigns",
            "List campaigns in workspace", campaigns.list_campaigns, {"limit": 25},
        ),
        OperationSpec(
            "campaigns.create", "Campaigns", "POST", "/api/v2/campaigns",
            "Create a new campaign", campaigns.create_campaign,
            {"name": "New Campaign", "email_list": [], "sequences": []},
        ),
        OperationSpec(
            "campaigns.get", "Campaigns", "GET", "/api/v2/campaigns/{id}",
            "Get campaign details", campaigns.get_campaign, {"campaign_id": ""},
        ),
        OperationSpec(
            "campaigns.update", "Campaigns", "PATCH", "/api/v2/campaigns/{id}",
            "Update campaign fields", campaigns.update_campaign,
            {"campaign_id": "", "name": "Updated Campaign"},
        ),
        OperationSpec(
            "campaigns.delete", "Campaigns", "DELETE", "/api/v2/campaigns/{id}",
            "Delete a campaign", campaigns.delete_campaign, {"campaign_id": ""},
        ),
        OperationSpec(
            "campaigns.activate", "Campaigns", "POST", "/api/v2/campaigns/{id}/activate",
            "Activate or resume a campaign", campaigns.activate_campaign, {"campaign_id": ""},
        ),
        OperationSpec(
            "campaigns.pause", "Campaigns", "POST", "/api/v2/campaigns/{id}/pause",
            "Pause an active campaign", campaigns.pause_campaign, {"campaign_id": ""},
        ),
        OperationSpec(
            "campaigns.duplicate", "Campaigns", "POST", "/api/v2/campaigns/{id}/duplicate",
            "Duplicate an existing campaign", campaigns.duplicate_campaign, {"campaign_id": ""},
        ),
        OperationSpec(
            "campaigns.search_by_contact", "Campaigns", "GET", "/api/v2/campaigns/search-by-contact",
            "Search campaigns by lead email", campaigns.search_campaigns_by_contact,
            {"search": "lead@example.com"},
        ),
        OperationSpec(
            "campaigns.sending_status", "Campaigns", "GET", "/api/v2/campaigns/{id}/sending-status",
            "Get campaign sending diagnostics", campaigns.get_campaign_sending_status,
            {"campaign_id": "", "with_ai_summary": True},
        ),
        OperationSpec(
            "campaigns.add_variables", "Campaigns", "POST", "/api/v2/campaigns/{id}/variables",
            "Add custom variables to a campaign", campaigns.add_campaign_variables,
            {"campaign_id": "", "variables": ["preview_url", "category"]},
        ),
        OperationSpec(
            "campaigns.export", "Campaigns", "POST", "/api/v2/campaigns/{id}/export",
            "Export campaign JSON", campaigns.export_campaign, {"campaign_id": ""},
        ),
        OperationSpec(
            "campaigns.count_launched", "Campaigns", "GET", "/api/v2/campaigns/count-launched",
            "Count launched campaigns", campaigns.count_launched_campaigns, {},
        ),

        # --- Leads ---
        OperationSpec(
            "leads.create", "Leads", "POST", "/api/v2/leads",
            "Create a single lead", leads.create_lead,
            {"email": "prospect@example.com", "first_name": "Alex", "company_name": "Acme Ltd"},
        ),
        OperationSpec(
            "leads.add", "Leads", "POST", "/api/v2/leads/add",
            "Bulk add leads to a campaign or list", leads.add_leads,
            {"campaign_id": "", "leads": [{"email": "prospect@example.com", "company_name": "Acme Ltd"}]},
        ),
        OperationSpec(
            "leads.list", "Leads", "POST", "/api/v2/leads/list",
            "List and filter leads", leads.list_leads, {"limit": 25},
        ),
        OperationSpec(
            "leads.get", "Leads", "GET", "/api/v2/leads/{id}",
            "Get a single lead by ID", leads.get_lead, {"lead_id": ""},
        ),
        OperationSpec(
            "leads.update", "Leads", "PATCH", "/api/v2/leads/{id}",
            "Update lead fields or custom variables", leads.update_lead,
            {"lead_id": "", "first_name": "Alex", "company_name": "Updated Co"},
        ),
        OperationSpec(
            "leads.delete", "Leads", "DELETE", "/api/v2/leads/{id}",
            "Delete a single lead", leads.delete_lead, {"lead_id": ""},
        ),
        OperationSpec(
            "leads.bulk_delete", "Leads", "DELETE", "/api/v2/leads",
            "Bulk delete leads", leads.bulk_delete_leads, {"ids": []},
        ),
        OperationSpec(
            "leads.move", "Leads", "POST", "/api/v2/leads/move",
            "Move or copy leads to a campaign/list", leads.move_leads,
            {"ids": [], "to_campaign_id": ""},
        ),
        OperationSpec(
            "leads.merge", "Leads", "POST", "/api/v2/leads/merge",
            "Merge two lead records", leads.merge_leads,
            {"lead_id": "", "destination_lead_id": ""},
        ),
        OperationSpec(
            "leads.update_interest_status", "Leads", "POST", "/api/v2/leads/update-interest-status",
            "Update lead interest status", leads.update_lead_interest_status,
            {"lead_email": "prospect@example.com", "interest_value": 1},
        ),
        OperationSpec(
            "leads.bulk_assign", "Leads", "POST", "/api/v2/leads/bulk-assign",
            "Bulk assign leads to a workspace user", leads.bulk_assign_leads,
            {"organization_user_id": "", "ids": []},
        ),
        OperationSpec(
            "leads.move_subsequence", "Leads", "POST", "/api/v2/leads/subsequence/move",
            "Move lead to a subsequence", leads.move_lead_subsequence,
            {"id": "", "subsequence_id": ""},
        ),
        OperationSpec(
            "leads.remove_subsequence", "Leads", "POST", "/api/v2/leads/subsequence/remove",
            "Remove lead from its subsequence", leads.remove_lead_subsequence, {"id": ""},
        ),

        # --- Lead Lists ---
        OperationSpec(
            "lead_lists.list", "Lead Lists", "GET", "/api/v2/lead-lists",
            "List lead lists", lead_lists.list_lead_lists, {"limit": 25},
        ),
        OperationSpec(
            "lead_lists.create", "Lead Lists", "POST", "/api/v2/lead-lists",
            "Create a lead list", lead_lists.create_lead_list, {"name": "UK Trades List"},
        ),
        OperationSpec(
            "lead_lists.get", "Lead Lists", "GET", "/api/v2/lead-lists/{id}",
            "Get lead list details", lead_lists.get_lead_list, {"list_id": ""},
        ),
        OperationSpec(
            "lead_lists.update", "Lead Lists", "PATCH", "/api/v2/lead-lists/{id}",
            "Update a lead list", lead_lists.update_lead_list, {"list_id": "", "name": "Renamed List"},
        ),
        OperationSpec(
            "lead_lists.delete", "Lead Lists", "DELETE", "/api/v2/lead-lists/{id}",
            "Delete a lead list", lead_lists.delete_lead_list, {"list_id": ""},
        ),
        OperationSpec(
            "lead_lists.verification_stats", "Lead Lists", "GET", "/api/v2/lead-lists/{id}/verification-stats",
            "Get verification stats for a lead list", lead_lists.get_lead_list_verification_stats,
            {"list_id": ""},
        ),

        # --- Accounts ---
        OperationSpec(
            "accounts.list", "Accounts", "GET", "/api/v2/accounts",
            "List sending email accounts", accounts.list_accounts, {"limit": 25},
        ),
        OperationSpec(
            "accounts.create", "Accounts", "POST", "/api/v2/accounts",
            "Create/connect a sending account", accounts.create_account,
            {
                "email": "", "first_name": "", "last_name": "", "provider_code": 1,
                "imap_username": "", "imap_password": "", "imap_host": "", "imap_port": 993,
                "smtp_username": "", "smtp_password": "", "smtp_host": "", "smtp_port": 465,
            },
        ),
        OperationSpec(
            "accounts.get", "Accounts", "GET", "/api/v2/accounts/{email}",
            "Get sending account details", accounts.get_account, {"email": ""},
        ),
        OperationSpec(
            "accounts.update", "Accounts", "PATCH", "/api/v2/accounts/{email}",
            "Update sending account settings", accounts.update_account,
            {"email": "", "daily_limit": 30},
        ),
        OperationSpec(
            "accounts.delete", "Accounts", "DELETE", "/api/v2/accounts/{email}",
            "Delete a sending account", accounts.delete_account, {"email": ""},
        ),
        OperationSpec(
            "accounts.pause", "Accounts", "POST", "/api/v2/accounts/{email}/pause",
            "Pause a sending account", accounts.pause_account, {"email": ""},
        ),
        OperationSpec(
            "accounts.resume", "Accounts", "POST", "/api/v2/accounts/{email}/resume",
            "Resume a paused sending account", accounts.resume_account, {"email": ""},
        ),
        OperationSpec(
            "accounts.mark_fixed", "Accounts", "POST", "/api/v2/accounts/{email}/mark-fixed",
            "Mark flagged account as fixed", accounts.mark_account_fixed, {"email": ""},
        ),
        OperationSpec(
            "accounts.enable_warmup", "Accounts", "POST", "/api/v2/accounts/warmup/enable",
            "Enable warmup for accounts", accounts.enable_warmup, {"emails": []},
        ),
        OperationSpec(
            "accounts.disable_warmup", "Accounts", "POST", "/api/v2/accounts/warmup/disable",
            "Disable warmup for accounts", accounts.disable_warmup, {"emails": []},
        ),
        OperationSpec(
            "accounts.test_vitals", "Accounts", "POST", "/api/v2/accounts/test/vitals",
            "Test account SMTP/IMAP/DNS vitals", accounts.test_account_vitals, {"accounts": []},
        ),
        OperationSpec(
            "accounts.campaign_mappings", "Accounts", "GET", "/api/v2/account-campaign-mappings/{email}",
            "List campaigns mapped to account", accounts.list_account_campaign_mappings, {"email": ""},
        ),

        # --- Subsequences ---
        OperationSpec(
            "subsequences.list", "Subsequences", "GET", "/api/v2/subsequences",
            "List campaign subsequences", subsequences.list_subsequences, {"parent_campaign": "", "limit": 25},
        ),
        OperationSpec(
            "subsequences.create", "Subsequences", "POST", "/api/v2/subsequences",
            "Create a campaign subsequence", subsequences.create_subsequence,
            {"parent_campaign": "", "name": "Interested Follow-up", "conditions": {}, "sequences": []},
        ),
        OperationSpec(
            "subsequences.get", "Subsequences", "GET", "/api/v2/subsequences/{id}",
            "Get subsequence details", subsequences.get_subsequence, {"subsequence_id": ""},
        ),
        OperationSpec(
            "subsequences.update", "Subsequences", "PATCH", "/api/v2/subsequences/{id}",
            "Update a subsequence", subsequences.update_subsequence,
            {"subsequence_id": "", "name": "Updated Subsequence"},
        ),
        OperationSpec(
            "subsequences.delete", "Subsequences", "DELETE", "/api/v2/subsequences/{id}",
            "Delete a subsequence", subsequences.delete_subsequence, {"subsequence_id": ""},
        ),
        OperationSpec(
            "subsequences.pause", "Subsequences", "POST", "/api/v2/subsequences/{id}/pause",
            "Pause a subsequence", subsequences.pause_subsequence, {"subsequence_id": ""},
        ),
        OperationSpec(
            "subsequences.resume", "Subsequences", "POST", "/api/v2/subsequences/{id}/resume",
            "Resume a subsequence", subsequences.resume_subsequence, {"subsequence_id": ""},
        ),
        OperationSpec(
            "subsequences.duplicate", "Subsequences", "POST", "/api/v2/subsequences/{id}/duplicate",
            "Duplicate a subsequence", subsequences.duplicate_subsequence, {"subsequence_id": ""},
        ),

        # --- Emails / Unibox ---
        OperationSpec(
            "emails.list", "Emails / Unibox", "GET", "/api/v2/emails",
            "List Unibox emails", emails.list_emails, {"limit": 25},
        ),
        OperationSpec(
            "emails.get", "Emails / Unibox", "GET", "/api/v2/emails/{id}",
            "Get email details", emails.get_email, {"email_id": ""},
        ),
        OperationSpec(
            "emails.update", "Emails / Unibox", "PATCH", "/api/v2/emails/{id}",
            "Update email state", emails.update_email, {"email_id": "", "is_unread": False},
        ),
        OperationSpec(
            "emails.delete", "Emails / Unibox", "DELETE", "/api/v2/emails/{id}",
            "Delete an email", emails.delete_email, {"email_id": ""},
        ),
        OperationSpec(
            "emails.reply", "Emails / Unibox", "POST", "/api/v2/emails/reply",
            "Reply to an email thread", emails.reply_email,
            {"reply_to_uuid": "", "eaccount": "", "subject": "Re: ", "body": {"html": "<p>Thanks!</p>"}},
        ),
        OperationSpec(
            "emails.forward", "Emails / Unibox", "POST", "/api/v2/emails/forward",
            "Forward an email", emails.forward_email,
            {
                "reply_to_uuid": "", "eaccount": "",
                "to_address_email_list": "", "subject": "Fwd: ", "body": {"html": "<p>FYI</p>"},
            },
        ),
        OperationSpec(
            "emails.test", "Emails / Unibox", "POST", "/api/v2/emails/test",
            "Send a test email", emails.send_test_email,
            {"eaccount": "", "to_address_email_list": "", "subject": "Test", "body": {"html": "<p>Test</p>"}},
        ),
        OperationSpec(
            "emails.unread_count", "Emails / Unibox", "GET", "/api/v2/emails/unread/count",
            "Get Unibox unread email count", emails.get_unread_count, {},
        ),
        OperationSpec(
            "emails.mark_thread_read", "Emails / Unibox", "POST", "/api/v2/emails/threads/{thread_id}/mark-as-read",
            "Mark a thread as read", emails.mark_thread_as_read, {"thread_id": ""},
        ),

        # --- Analytics ---
        OperationSpec(
            "analytics.campaigns", "Analytics", "GET", "/api/v2/campaigns/analytics",
            "Get campaign analytics", analytics.get_campaign_analytics, {},
        ),
        OperationSpec(
            "analytics.campaigns_overview", "Analytics", "GET", "/api/v2/campaigns/analytics/overview",
            "Get aggregated campaign analytics overview", analytics.get_campaign_analytics_overview, {},
        ),
        OperationSpec(
            "analytics.campaigns_daily", "Analytics", "GET", "/api/v2/campaigns/analytics/daily",
            "Get daily campaign analytics", analytics.get_campaign_daily_analytics, {},
        ),
        OperationSpec(
            "analytics.campaigns_steps", "Analytics", "GET", "/api/v2/campaigns/analytics/steps",
            "Get campaign step-by-step analytics", analytics.get_campaign_step_analytics, {},
        ),
        OperationSpec(
            "analytics.accounts_daily", "Analytics", "GET", "/api/v2/accounts/analytics/daily",
            "Get daily account analytics", analytics.get_account_daily_analytics, {},
        ),
        OperationSpec(
            "analytics.warmup", "Analytics", "POST", "/api/v2/accounts/warmup-analytics",
            "Get account warmup analytics", analytics.get_warmup_analytics, {"emails": []},
        ),

        # --- Lead Labels ---
        OperationSpec(
            "lead_labels.list", "Lead Labels", "GET", "/api/v2/lead-labels",
            "List lead labels", lead_labels.list_lead_labels, {"limit": 50},
        ),
        OperationSpec(
            "lead_labels.create", "Lead Labels", "POST", "/api/v2/lead-labels",
            "Create a lead label", lead_labels.create_lead_label,
            {"label": "Hot Lead", "interest_status_label": "positive"},
        ),
        OperationSpec(
            "lead_labels.get", "Lead Labels", "GET", "/api/v2/lead-labels/{id}",
            "Get lead label", lead_labels.get_lead_label, {"label_id": ""},
        ),
        OperationSpec(
            "lead_labels.update", "Lead Labels", "PATCH", "/api/v2/lead-labels/{id}",
            "Update lead label", lead_labels.update_lead_label, {"label_id": "", "label": "Updated Label"},
        ),
        OperationSpec(
            "lead_labels.delete", "Lead Labels", "DELETE", "/api/v2/lead-labels/{id}",
            "Delete lead label", lead_labels.delete_lead_label, {"label_id": ""},
        ),
        OperationSpec(
            "lead_labels.ai_reply_label", "Lead Labels", "POST", "/api/v2/lead-labels/ai-reply-label",
            "Test AI reply label prediction", lead_labels.test_ai_reply_label,
            {"reply_text": "Sure, let's schedule a call tomorrow!"},
        ),

        # --- Custom Tags ---
        OperationSpec(
            "custom_tags.list", "Custom Tags", "GET", "/api/v2/custom-tags",
            "List custom tags", custom_tags.list_custom_tags, {"limit": 50},
        ),
        OperationSpec(
            "custom_tags.create", "Custom Tags", "POST", "/api/v2/custom-tags",
            "Create a custom tag", custom_tags.create_custom_tag, {"label": "UK Trades"},
        ),
        OperationSpec(
            "custom_tags.get", "Custom Tags", "GET", "/api/v2/custom-tags/{id}",
            "Get custom tag", custom_tags.get_custom_tag, {"tag_id": ""},
        ),
        OperationSpec(
            "custom_tags.update", "Custom Tags", "PATCH", "/api/v2/custom-tags/{id}",
            "Update custom tag", custom_tags.update_custom_tag, {"tag_id": "", "label": "Updated Tag"},
        ),
        OperationSpec(
            "custom_tags.delete", "Custom Tags", "DELETE", "/api/v2/custom-tags/{id}",
            "Delete custom tag", custom_tags.delete_custom_tag, {"tag_id": ""},
        ),
        OperationSpec(
            "custom_tags.toggle_resource", "Custom Tags", "POST", "/api/v2/custom-tags/toggle-resource",
            "Assign or unassign tags on accounts/campaigns", custom_tags.toggle_tag_resource,
            {"tag_ids": [], "resource_ids": [], "resource_type": 2, "assign": True},
        ),
        OperationSpec(
            "custom_tags.mappings", "Custom Tags", "GET", "/api/v2/custom-tag-mappings",
            "List custom tag mappings", custom_tags.list_custom_tag_mappings, {"limit": 50},
        ),

        # --- Block List ---
        OperationSpec(
            "block_list.list", "Block List", "GET", "/api/v2/block-lists-entries",
            "List block list entries", block_list.list_block_list_entries, {"limit": 50},
        ),
        OperationSpec(
            "block_list.create", "Block List", "POST", "/api/v2/block-lists-entries",
            "Add email or domain to block list", block_list.create_block_list_entry,
            {"bl_value": "spam@example.com"},
        ),
        OperationSpec(
            "block_list.get", "Block List", "GET", "/api/v2/block-lists-entries/{id}",
            "Get block list entry", block_list.get_block_list_entry, {"entry_id": ""},
        ),
        OperationSpec(
            "block_list.update", "Block List", "PATCH", "/api/v2/block-lists-entries/{id}",
            "Update block list entry", block_list.update_block_list_entry,
            {"entry_id": "", "bl_value": "blocked.com"},
        ),
        OperationSpec(
            "block_list.delete", "Block List", "DELETE", "/api/v2/block-lists-entries/{id}",
            "Delete block list entry", block_list.delete_block_list_entry, {"entry_id": ""},
        ),
        OperationSpec(
            "block_list.bulk_delete", "Block List", "POST", "/api/v2/block-lists-entries/bulk-delete",
            "Bulk delete block list entries", block_list.bulk_delete_block_list_entries, {"ids": []},
        ),
        OperationSpec(
            "block_list.download", "Block List", "GET", "/api/v2/block-lists-entries/download",
            "Download block list CSV", block_list.download_block_list, {},
        ),

        # --- Webhooks ---
        OperationSpec(
            "webhooks.list", "Webhooks", "GET", "/api/v2/webhooks",
            "List webhook subscriptions", webhooks.list_webhooks, {"limit": 25},
        ),
        OperationSpec(
            "webhooks.create", "Webhooks", "POST", "/api/v2/webhooks",
            "Create a webhook subscription", webhooks.create_webhook,
            {"target_hook_url": "https://api.cosycontent.com/webhooks/instantly/", "event_type": "all_events"},
        ),
        OperationSpec(
            "webhooks.get", "Webhooks", "GET", "/api/v2/webhooks/{id}",
            "Get webhook details", webhooks.get_webhook, {"webhook_id": ""},
        ),
        OperationSpec(
            "webhooks.update", "Webhooks", "PATCH", "/api/v2/webhooks/{id}",
            "Update a webhook", webhooks.update_webhook, {"webhook_id": "", "name": "Updated Webhook"},
        ),
        OperationSpec(
            "webhooks.delete", "Webhooks", "DELETE", "/api/v2/webhooks/{id}",
            "Delete a webhook", webhooks.delete_webhook, {"webhook_id": ""},
        ),
        OperationSpec(
            "webhooks.event_types", "Webhooks", "GET", "/api/v2/webhooks/event-types",
            "List available webhook event types", webhooks.list_webhook_event_types, {},
        ),
        OperationSpec(
            "webhooks.test", "Webhooks", "POST", "/api/v2/webhooks/{id}/test",
            "Send a test webhook event", webhooks.test_webhook, {"webhook_id": ""},
        ),
        OperationSpec(
            "webhooks.resume", "Webhooks", "POST", "/api/v2/webhooks/{id}/resume",
            "Resume a paused webhook", webhooks.resume_webhook, {"webhook_id": ""},
        ),
        OperationSpec(
            "webhooks.aggregates", "Webhooks", "GET", "/api/v2/webhooks/aggregates",
            "Get webhook delivery aggregates", webhooks.get_webhook_aggregates, {},
        ),

        # --- Email Verification ---
        OperationSpec(
            "email_verification.verify", "Email Verification", "POST", "/api/v2/email-verification",
            "Verify an email address", email_verification.verify_email, {"email": "test@example.com"},
        ),
        OperationSpec(
            "email_verification.status", "Email Verification", "GET", "/api/v2/email-verification/{email}",
            "Get email verification status", email_verification.get_email_verification_status,
            {"email": "test@example.com"},
        ),

        # --- SuperSearch Enrichment ---
        OperationSpec(
            "supersearch.create", "SuperSearch", "POST", "/api/v2/supersearch-enrichment",
            "Create enrichment configuration", supersearch.create_enrichment,
            {"resource_id": "", "type": "work_email_enrichment"},
        ),
        OperationSpec(
            "supersearch.get", "SuperSearch", "GET", "/api/v2/supersearch-enrichment/{resource_id}",
            "Get enrichment details", supersearch.get_enrichment, {"resource_id": ""},
        ),
        OperationSpec(
            "supersearch.update_settings", "SuperSearch", "PATCH", "/api/v2/supersearch-enrichment/{resource_id}/settings",
            "Update enrichment settings", supersearch.update_enrichment_settings,
            {"resource_id": "", "auto_update": True},
        ),
        OperationSpec(
            "supersearch.run", "SuperSearch", "POST", "/api/v2/supersearch-enrichment/run",
            "Run enrichment on a resource", supersearch.run_enrichment, {"resource_id": ""},
        ),
        OperationSpec(
            "supersearch.history", "SuperSearch", "GET", "/api/v2/supersearch-enrichment/history/{resource_id}",
            "Get enrichment history", supersearch.get_enrichment_history, {"resource_id": ""},
        ),
        OperationSpec(
            "supersearch.create_ai", "SuperSearch", "POST", "/api/v2/supersearch-enrichment/ai",
            "Create AI enrichment prompt", supersearch.create_ai_enrichment,
            {"resource_id": "", "prompt": "Summarize company", "output_column": "summary"},
        ),
        OperationSpec(
            "supersearch.ai_in_progress", "SuperSearch", "GET", "/api/v2/supersearch-enrichment/ai/{resource_id}/in-progress",
            "Check AI enrichment in-progress status", supersearch.get_ai_enrichment_in_progress, {"resource_id": ""},
        ),
        OperationSpec(
            "supersearch.enrich_leads", "SuperSearch", "POST", "/api/v2/supersearch-enrichment/enrich-leads-from-supersearch",
            "Enrich leads from SuperSearch", supersearch.enrich_leads_from_supersearch,
            {"search_filters": {}, "limit": 10},
        ),
        OperationSpec(
            "supersearch.count_leads", "SuperSearch", "POST", "/api/v2/supersearch-enrichment/count-leads-from-supersearch",
            "Count matching SuperSearch leads", supersearch.count_leads_from_supersearch,
            {"search_filters": {}},
        ),
        OperationSpec(
            "supersearch.preview_leads", "SuperSearch", "POST", "/api/v2/supersearch-enrichment/preview-leads-from-supersearch",
            "Preview matching SuperSearch leads", supersearch.preview_leads_from_supersearch,
            {"search_filters": {}},
        ),

        # --- Inbox Placement ---
        OperationSpec(
            "inbox_placement.list_tests", "Inbox Placement", "GET", "/api/v2/inbox-placement-tests",
            "List inbox placement tests", inbox_placement.list_inbox_placement_tests, {"limit": 25},
        ),
        OperationSpec(
            "inbox_placement.create_test", "Inbox Placement", "POST", "/api/v2/inbox-placement-tests",
            "Create inbox placement test", inbox_placement.create_inbox_placement_test,
            {"name": "Deliverability Check", "type": 1, "email_subject": "Hi", "email_body": "Hello", "recipients_labels": []},
        ),
        OperationSpec(
            "inbox_placement.get_test", "Inbox Placement", "GET", "/api/v2/inbox-placement-tests/{id}",
            "Get inbox placement test", inbox_placement.get_inbox_placement_test, {"test_id": ""},
        ),
        OperationSpec(
            "inbox_placement.update_test", "Inbox Placement", "PATCH", "/api/v2/inbox-placement-tests/{id}",
            "Update inbox placement test", inbox_placement.update_inbox_placement_test, {"test_id": "", "name": "Updated Test"},
        ),
        OperationSpec(
            "inbox_placement.delete_test", "Inbox Placement", "DELETE", "/api/v2/inbox-placement-tests/{id}",
            "Delete inbox placement test", inbox_placement.delete_inbox_placement_test, {"test_id": ""},
        ),
        OperationSpec(
            "inbox_placement.esp_options", "Inbox Placement", "GET", "/api/v2/inbox-placement-tests/email-service-provider-options",
            "List ESP options", inbox_placement.get_esp_options, {},
        ),
        OperationSpec(
            "inbox_placement.list_analytics", "Inbox Placement", "GET", "/api/v2/inbox-placement-analytics",
            "List inbox placement analytics", inbox_placement.list_inbox_placement_analytics, {"test_id": ""},
        ),
        OperationSpec(
            "inbox_placement.get_analytics", "Inbox Placement", "GET", "/api/v2/inbox-placement-analytics/{id}",
            "Get inbox placement analytics item", inbox_placement.get_inbox_placement_analytics, {"analytics_id": ""},
        ),
        OperationSpec(
            "inbox_placement.stats_by_test", "Inbox Placement", "POST", "/api/v2/inbox-placement-analytics/stats-by-test-id",
            "Get placement stats by test ID", inbox_placement.get_stats_by_test, {"test_ids": []},
        ),
        OperationSpec(
            "inbox_placement.stats_by_date", "Inbox Placement", "POST", "/api/v2/inbox-placement-analytics/stats-by-date",
            "Get placement stats by date", inbox_placement.get_stats_by_date, {"test_id": ""},
        ),
        OperationSpec(
            "inbox_placement.deliverability_insights", "Inbox Placement", "POST", "/api/v2/inbox-placement-analytics/deliverability-insights",
            "Get deliverability insights", inbox_placement.get_deliverability_insights, {"test_id": ""},
        ),

        # --- DFY Orders ---
        OperationSpec(
            "dfy_orders.list", "DFY Orders", "GET", "/api/v2/dfy-email-account-orders",
            "List DFY email account orders", dfy_orders.list_dfy_orders, {"limit": 25},
        ),
        OperationSpec(
            "dfy_orders.create", "DFY Orders", "POST", "/api/v2/dfy-email-account-orders",
            "Place a DFY email account order", dfy_orders.create_dfy_order,
            {"items": [], "simulation": True},
        ),
        OperationSpec(
            "dfy_orders.accounts", "DFY Orders", "GET", "/api/v2/dfy-email-account-orders/accounts",
            "List DFY ordered accounts", dfy_orders.list_dfy_order_accounts, {"limit": 25},
        ),
        OperationSpec(
            "dfy_orders.cancel_accounts", "DFY Orders", "POST", "/api/v2/dfy-email-account-orders/accounts/cancel",
            "Cancel DFY email accounts", dfy_orders.cancel_dfy_accounts, {"emails": []},
        ),
        OperationSpec(
            "dfy_orders.check_domains", "DFY Orders", "POST", "/api/v2/dfy-email-account-orders/domains/check",
            "Check domain availability", dfy_orders.check_domains, {"domains": ["example.com"]},
        ),
        OperationSpec(
            "dfy_orders.pre_warmed_domains", "DFY Orders", "POST", "/api/v2/dfy-email-account-orders/domains/pre-warmed-up-list",
            "List pre-warmed-up domains", dfy_orders.pre_warmed_domains, {"extensions": ["com", "co.uk"]},
        ),
        OperationSpec(
            "dfy_orders.similar_domains", "DFY Orders", "POST", "/api/v2/dfy-email-account-orders/domains/similar",
            "Generate similar domains", dfy_orders.similar_domains, {"domain": "cosycontent.com"},
        ),

        # --- Workspaces & Members ---
        OperationSpec(
            "workspaces.current", "Workspaces", "GET", "/api/v2/workspaces/current",
            "Get current workspace", workspaces.get_current_workspace, {},
        ),
        OperationSpec(
            "workspaces.update_current", "Workspaces", "PATCH", "/api/v2/workspaces/current",
            "Update current workspace", workspaces.update_current_workspace, {"name": "Cosy Content"},
        ),
        OperationSpec(
            "workspaces.list_members", "Workspaces", "GET", "/api/v2/workspace-members",
            "List workspace members", workspaces.list_workspace_members, {"limit": 50},
        ),
        OperationSpec(
            "workspaces.create_member", "Workspaces", "POST", "/api/v2/workspace-members",
            "Add workspace member", workspaces.create_workspace_member,
            {"email": "team@cosycontent.com", "role": "editor"},
        ),
        OperationSpec(
            "workspaces.update_member", "Workspaces", "PATCH", "/api/v2/workspace-members/{id}",
            "Update workspace member", workspaces.update_workspace_member, {"member_id": "", "role": "admin"},
        ),
        OperationSpec(
            "workspaces.delete_member", "Workspaces", "DELETE", "/api/v2/workspace-members/{id}",
            "Remove workspace member", workspaces.delete_workspace_member, {"member_id": ""},
        ),
        OperationSpec(
            "workspaces.list_group_members", "Workspaces", "GET", "/api/v2/workspace-group-members",
            "List workspace group members", workspaces.list_workspace_group_members, {"limit": 50},
        ),
        OperationSpec(
            "workspaces.create_group_member", "Workspaces", "POST", "/api/v2/workspace-group-members",
            "Add workspace group member", workspaces.create_workspace_group_member, {"sub_workspace_id": ""},
        ),
        OperationSpec(
            "workspaces.delete_group_member", "Workspaces", "DELETE", "/api/v2/workspace-group-members/{id}",
            "Remove workspace group member", workspaces.delete_workspace_group_member, {"member_id": ""},
        ),
        OperationSpec(
            "workspaces.admin_group", "Workspaces", "GET", "/api/v2/workspace-group-members/admin",
            "Get admin workspace group", workspaces.get_admin_workspace_group, {},
        ),

        # --- Workspace Admin (API Keys, Audit Logs, Background Jobs) ---
        OperationSpec(
            "workspace_admin.list_api_keys", "Workspace Admin", "GET", "/api/v2/api-keys",
            "List API keys", workspace_admin.list_api_keys, {"limit": 25},
        ),
        OperationSpec(
            "workspace_admin.create_api_key", "Workspace Admin", "POST", "/api/v2/api-keys",
            "Create scoped API key", workspace_admin.create_api_key,
            {"name": "Backend Key", "scopes": ["all:all"]},
        ),
        OperationSpec(
            "workspace_admin.delete_api_key", "Workspace Admin", "DELETE", "/api/v2/api-keys/{id}",
            "Delete API key", workspace_admin.delete_api_key, {"api_key_id": ""},
        ),
        OperationSpec(
            "workspace_admin.list_audit_logs", "Workspace Admin", "GET", "/api/v2/audit-logs",
            "List workspace audit logs", workspace_admin.list_audit_logs, {"limit": 25},
        ),
        OperationSpec(
            "workspace_admin.list_background_jobs", "Workspace Admin", "GET", "/api/v2/background-jobs",
            "List background jobs", workspace_admin.list_background_jobs, {"limit": 25},
        ),
        OperationSpec(
            "workspace_admin.get_background_job", "Workspace Admin", "GET", "/api/v2/background-jobs/{id}",
            "Get background job status", workspace_admin.get_background_job, {"job_id": ""},
        ),
    ]
    return {spec.key: spec for spec in specs}


OPERATIONS: dict[str, OperationSpec] = _build_registry()


def invoke_operation(key: str, params: dict[str, Any] | None = None, *, client=None) -> Any:
    """Invoke any registered Instantly API v2 operation by key."""
    spec = OPERATIONS.get(key)
    if spec is None:
        raise KeyError(f"Unknown Instantly operation: {key!r}")
    kwargs = dict(params or {})
    if client is not None:
        kwargs["client"] = client
    return spec.fn(**kwargs)
