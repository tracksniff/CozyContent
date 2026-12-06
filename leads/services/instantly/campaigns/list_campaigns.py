"""Instantly API v2: List Campaigns (``GET /api/v2/campaigns``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_campaigns(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    search: str | None = None,
    status: int | None = None,
    tag_ids: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List campaigns with optional pagination, search, status, and tag filters."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        search=search,
        status=status,
        tag_ids=tag_ids,
    )
    return get_client(client).get("/campaigns", params=params)
