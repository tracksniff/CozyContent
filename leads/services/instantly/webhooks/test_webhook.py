"""Instantly API v2: Test Webhook (``POST /api/v2/webhooks/{id}/test``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def test_webhook(
    webhook_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Send a test payload to a webhook subscription."""
    return get_client(client).post(f"/webhooks/{encode_path_segment(webhook_id)}/test")
