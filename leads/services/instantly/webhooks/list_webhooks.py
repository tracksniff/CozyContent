"""Instantly API v2: List Webhooks (``GET /api/v2/webhooks``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_webhooks(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    campaign: str | None = None,
    event_type: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List webhook subscriptions."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        campaign=campaign,
        event_type=event_type,
    )
    return get_client(client).get("/webhooks", params=params)
