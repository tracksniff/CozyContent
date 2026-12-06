"""Instantly API v2: Bulk Assign Leads (``POST /api/v2/leads/bulk-assign``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def bulk_assign_leads(
    organization_user_id: str,
    *,
    ids: list[str] | None = None,
    campaign: str | None = None,
    list_id: str | None = None,
    search: str | None = None,
    filter: str | None = None,  # noqa: A002
    in_campaign: bool | None = None,
    in_list: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Bulk assign leads to a workspace organization user."""
    payload = build_payload(
        extra=extra,
        organization_user_id=organization_user_id,
        ids=ids,
        campaign=campaign,
        list_id=list_id,
        search=search,
        filter=filter,
        in_campaign=in_campaign,
        in_list=in_list,
    )
    return get_client(client).post("/leads/bulk-assign", json=payload)
