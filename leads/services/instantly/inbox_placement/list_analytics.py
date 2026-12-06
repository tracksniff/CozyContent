"""Instantly API v2: List Inbox Placement Analytics (``GET /api/v2/inbox-placement-analytics``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_inbox_placement_analytics(
    test_id: str,
    *,
    limit: int = 25,
    starting_after: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List email-level inbox placement analytics records for a test."""
    params = build_payload(
        extra=extra,
        test_id=test_id,
        limit=limit,
        starting_after=starting_after,
        date_from=date_from,
        date_to=date_to,
    )
    return get_client(client).get("/inbox-placement-analytics", params=params)
