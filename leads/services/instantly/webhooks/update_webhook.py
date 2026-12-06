"""Instantly API v2: Update Webhook (``PATCH /api/v2/webhooks/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_webhook(
    webhook_id: str,
    *,
    target_hook_url: str | None = None,
    event_type: str | None = None,
    campaign: str | None = None,
    name: str | None = None,
    headers: dict[str, str] | None = None,
    custom_interest_value: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update an existing webhook subscription."""
    payload = build_payload(
        extra=extra,
        target_hook_url=target_hook_url,
        event_type=event_type,
        campaign=campaign,
        name=name,
        headers=headers,
        custom_interest_value=custom_interest_value,
    )
    return get_client(client).patch(
        f"/webhooks/{encode_path_segment(webhook_id)}",
        json=payload,
    )
