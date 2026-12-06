"""Instantly API v2: Cancel DFY Email Accounts (``POST /api/v2/dfy-email-account-orders/accounts/cancel``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def cancel_dfy_accounts(
    emails: list[str],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Cancel active DFY email account subscriptions."""
    payload = build_payload(extra=extra, emails=emails)
    return get_client(client).post(
        "/dfy-email-account-orders/accounts/cancel",
        json=payload,
    )
