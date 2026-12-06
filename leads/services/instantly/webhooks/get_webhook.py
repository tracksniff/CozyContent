"""Instantly API v2: Get Webhook (``GET /api/v2/webhooks/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_webhook(
    webhook_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single webhook subscription by UUID."""
    return get_client(client).get(f"/webhooks/{encode_path_segment(webhook_id)}")
