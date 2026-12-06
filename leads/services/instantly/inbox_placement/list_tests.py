"""Instantly API v2: List Inbox Placement Tests (``GET /api/v2/inbox-placement-tests``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_inbox_placement_tests(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    search: str | None = None,
    status: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List inbox placement tests."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        search=search,
        status=status,
    )
    return get_client(client).get("/inbox-placement-tests", params=params)
