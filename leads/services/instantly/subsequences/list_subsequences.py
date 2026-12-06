"""Instantly API v2: List Subsequences (``GET /api/v2/subsequences``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_subsequences(
    parent_campaign: str,
    *,
    limit: int = 25,
    starting_after: str | None = None,
    search: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List subsequences belonging to a parent campaign."""
    params = build_payload(
        extra=extra,
        parent_campaign=parent_campaign,
        limit=limit,
        starting_after=starting_after,
        search=search,
    )
    return get_client(client).get("/subsequences", params=params)
