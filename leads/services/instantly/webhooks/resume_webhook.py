"""Instantly API v2: Resume Webhook (``POST /api/v2/webhooks/{id}/resume``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def resume_webhook(
    webhook_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Resume a paused or disabled webhook subscription."""
    return get_client(client).post(f"/webhooks/{encode_path_segment(webhook_id)}/resume")
