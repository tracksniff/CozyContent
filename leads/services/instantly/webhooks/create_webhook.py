"""Instantly API v2: Create Webhook (``POST /api/v2/webhooks``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_webhook(
    target_hook_url: str,
    *,
    event_type: str | None = None,
    campaign: str | None = None,
    name: str | None = None,
    headers: dict[str, str] | None = None,
    custom_interest_value: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create a webhook subscription in Instantly."""
    payload = build_payload(
        extra=extra,
        target_hook_url=target_hook_url,
        event_type=event_type,
        campaign=campaign,
        name=name,
        headers=headers,
        custom_interest_value=custom_interest_value,
    )
    return get_client(client).post("/webhooks", json=payload)
