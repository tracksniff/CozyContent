"""Instantly API v2: Test Account Vitals (``POST /api/v2/accounts/test/vitals``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def test_account_vitals(
    accounts: list[str],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Run SMTP/IMAP/DNS vitals diagnostics on one or more email accounts."""
    payload = build_payload(extra=extra, accounts=accounts)
    return get_client(client).post("/accounts/test/vitals", json=payload)
