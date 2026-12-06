"""Instantly API v2: Get Warmup Analytics (``POST /api/v2/accounts/warmup-analytics``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def get_warmup_analytics(
    emails: list[str],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Retrieve warmup deliverability and health analytics for email accounts."""
    payload = build_payload(extra=extra, emails=emails)
    return get_client(client).post("/accounts/warmup-analytics", json=payload)
