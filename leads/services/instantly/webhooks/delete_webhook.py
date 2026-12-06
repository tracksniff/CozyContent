"""Instantly API v2: Delete Webhook (``DELETE /api/v2/webhooks/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_webhook(
    webhook_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete a webhook subscription by UUID."""
    return get_client(client).delete(f"/webhooks/{encode_path_segment(webhook_id)}")
