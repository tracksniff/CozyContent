"""Instantly API v2: Generate Similar Domains (``POST /api/v2/dfy-email-account-orders/domains/similar``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def similar_domains(
    domain: str,
    *,
    mode: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Generate similar available domain suggestions for outreach."""
    payload = build_payload(extra=extra, domain=domain, mode=mode)
    return get_client(client).post(
        "/dfy-email-account-orders/domains/similar",
        json=payload,
    )
