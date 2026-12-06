"""Instantly API v2: Send Test Email (``POST /api/v2/emails/test``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def send_test_email(
    eaccount: str,
    to_address_email_list: str,
    subject: str,
    body: dict[str, Any],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Send a test email through a connected sending account."""
    payload = build_payload(
        extra=extra,
        eaccount=eaccount,
        to_address_email_list=to_address_email_list,
        subject=subject,
        body=body,
    )
    return get_client(client).post("/emails/test", json=payload)
