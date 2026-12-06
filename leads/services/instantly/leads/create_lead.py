"""Instantly API v2: Create Lead (``POST /api/v2/leads``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_lead(
    email: str,
    *,
    campaign: str | None = None,
    list_id: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
    company_name: str | None = None,
    phone: str | None = None,
    website: str | None = None,
    personalization: str | None = None,
    lt_interest_status: int | None = None,
    pl_value_lead: float | None = None,
    assigned_to: str | None = None,
    skip_if_in_workspace: bool | None = None,
    skip_if_in_campaign: bool | None = None,
    skip_if_in_list: bool | None = None,
    verify_leads_on_import: bool | None = None,
    custom_variables: dict[str, Any] | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create a single lead in Instantly (optionally attached to a campaign or list)."""
    payload = build_payload(
        extra=extra,
        email=email,
        campaign=campaign,
        list_id=list_id,
        first_name=first_name,
        last_name=last_name,
        company_name=company_name,
        phone=phone,
        website=website,
        personalization=personalization,
        lt_interest_status=lt_interest_status,
        pl_value_lead=pl_value_lead,
        assigned_to=assigned_to,
        skip_if_in_workspace=skip_if_in_workspace,
        skip_if_in_campaign=skip_if_in_campaign,
        skip_if_in_list=skip_if_in_list,
        verify_leads_on_import=verify_leads_on_import,
        custom_variables=custom_variables,
    )
    return get_client(client).post("/leads", json=payload)
