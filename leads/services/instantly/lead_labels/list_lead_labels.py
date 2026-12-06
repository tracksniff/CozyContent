"""Instantly API v2: List Lead Labels (``GET /api/v2/lead-labels``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_lead_labels(
    *,
    limit: int = 50,
    starting_after: str | None = None,
    search: str | None = None,
    interest_status: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List custom lead labels in the workspace."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        search=search,
        interest_status=interest_status,
    )
    return get_client(client).get("/lead-labels", params=params)
