"""Instantly API v2: List Lead Lists (``GET /api/v2/lead-lists``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_lead_lists(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    search: str | None = None,
    has_enrichment_task: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List lead lists with optional search and pagination."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        search=search,
        has_enrichment_task=has_enrichment_task,
    )
    return get_client(client).get("/lead-lists", params=params)
