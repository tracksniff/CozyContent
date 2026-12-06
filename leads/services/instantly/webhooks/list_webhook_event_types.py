"""Instantly API v2: List Webhook Event Types (``GET /api/v2/webhooks/event-types``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, get_client


def list_webhook_event_types(
    *,
    client: InstantlyClient | None = None,
) -> Any:
    """List all supported Instantly webhook event types."""
    return get_client(client).get("/webhooks/event-types")
