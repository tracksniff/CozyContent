"""Instantly API v2: List Leads (``POST /api/v2/leads/list``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_leads(
    *,
    campaign: str | None = None,
    list_id: str | None = None,
    search: str | None = None,
    filter: str | None = None,  # noqa: A002 - matches Instantly API v2 field name
    contacts: list[str] | None = None,
    ids: list[str] | None = None,
    in_campaign: bool | None = None,
    in_list: bool | None = None,
    is_website_visitor: bool | None = None,
    distinct_contacts: bool | None = None,
    enrichment_status: int | None = None,
    organization_user_ids: list[str] | None = None,
    limit: int = 25,
    starting_after: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List and filter leads with cursor-based pagination."""
    payload = build_payload(
        extra=extra,
        campaign=campaign,
        list_id=list_id,
        search=search,
        filter=filter,
        contacts=contacts,
        ids=ids,
        in_campaign=in_campaign,
        in_list=in_list,
        is_website_visitor=is_website_visitor,
        distinct_contacts=distinct_contacts,
        enrichment_status=enrichment_status,
        organization_user_ids=organization_user_ids,
        limit=limit,
        starting_after=starting_after,
    )
    return get_client(client).post("/leads/list", json=payload)
