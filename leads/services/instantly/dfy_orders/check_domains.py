"""Instantly API v2: Check DFY Domain Availability (``POST /api/v2/dfy-email-account-orders/domains/check``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def check_domains(
    domains: list[str],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Check domain availability for DFY email account provisioning."""
    payload = build_payload(extra=extra, domains=domains)
    return get_client(client).post("/dfy-email-account-orders/domains/check", json=payload)
