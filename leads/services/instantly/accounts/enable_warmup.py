"""Instantly API v2: Enable Account Warmup (``POST /api/v2/accounts/warmup/enable``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def enable_warmup(
    emails: list[str],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Enable warmup for one or more sending email accounts."""
    payload = build_payload(extra=extra, emails=emails)
    return get_client(client).post("/accounts/warmup/enable", json=payload)
