"""Instantly API v2: Get Webhook Aggregates (``GET /api/v2/webhooks/aggregates``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def get_webhook_aggregates(
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Get webhook delivery aggregates grouped by date."""
    params = build_payload(extra=extra, start_date=start_date, end_date=end_date) or None
    return get_client(client).get("/webhooks/aggregates", params=params)
