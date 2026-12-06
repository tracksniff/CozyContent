"""Instantly API v2: Add Leads in Bulk (``POST /api/v2/leads/add``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def add_leads(
    leads: list[dict[str, Any]],
    *,
    campaign_id: str | None = None,
    list_id: str | None = None,
    skip_if_in_workspace: bool = True,
    skip_if_in_campaign: bool = True,
    skip_if_in_list: bool = False,
    verify_leads_on_import: bool | None = None,
    blocklist_id: str | None = None,
    assigned_to: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Bulk add up to 1,000 leads to an Instantly campaign or lead list."""
    payload = build_payload(
        extra=extra,
        leads=leads,
        campaign_id=campaign_id,
        list_id=list_id,
        skip_if_in_workspace=skip_if_in_workspace,
        skip_if_in_campaign=skip_if_in_campaign,
        skip_if_in_list=skip_if_in_list,
        verify_leads_on_import=verify_leads_on_import,
        blocklist_id=blocklist_id,
        assigned_to=assigned_to,
    )
    return get_client(client).post("/leads/add", json=payload)
