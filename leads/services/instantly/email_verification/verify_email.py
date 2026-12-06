"""Instantly API v2: Verify Email (``POST /api/v2/email-verification``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def verify_email(
    email: str,
    *,
    webhook_url: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Submit an email address for deliverability verification."""
    payload = build_payload(extra=extra, email=email, webhook_url=webhook_url)
    return get_client(client).post("/email-verification", json=payload)
