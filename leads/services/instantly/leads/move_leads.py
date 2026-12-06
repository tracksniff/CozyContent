"""Instantly API v2: Move Leads (``POST /api/v2/leads/move``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def move_leads(
    *,
    to_campaign_id: str | None = None,
    to_list_id: str | None = None,
    ids: list[str] | None = None,
    search: str | None = None,
    filter: str | None = None,  # noqa: A002
    campaign: str | None = None,
    list_id: str | None = None,
    in_campaign: bool | None = None,
    in_list: bool | None = None,
    copy_leads: bool | None = None,
    check_duplicates_in_campaigns: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Move (or copy) leads between campaigns or lead lists (returns background job)."""
    payload = build_payload(
        extra=extra,
        to_campaign_id=to_campaign_id,
        to_list_id=to_list_id,
        ids=ids,
        search=search,
        filter=filter,
        campaign=campaign,
        list_id=list_id,
        in_campaign=in_campaign,
        in_list=in_list,
        copy_leads=copy_leads,
        check_duplicates_in_campaigns=check_duplicates_in_campaigns,
    )
    return get_client(client).post("/leads/move", json=payload)
