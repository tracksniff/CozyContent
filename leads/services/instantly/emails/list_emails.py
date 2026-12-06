"""Instantly API v2: List Emails (``GET /api/v2/emails``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_emails(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    search: str | None = None,
    campaign_id: str | None = None,
    lead: str | None = None,
    eaccount: str | None = None,
    email_type: str | None = None,
    is_unread: bool | None = None,
    i_status: int | None = None,
    mode: str | None = None,
    sort_order: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List Unibox emails with campaign, lead, unread, and account filters."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        search=search,
        campaign_id=campaign_id,
        lead=lead,
        eaccount=eaccount,
        email_type=email_type,
        is_unread=is_unread,
        i_status=i_status,
        mode=mode,
        sort_order=sort_order,
    )
    return get_client(client).get("/emails", params=params)
