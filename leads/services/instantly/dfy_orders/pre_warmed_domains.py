"""Instantly API v2: List Pre-Warmed Domains (``POST /api/v2/dfy-email-account-orders/domains/pre-warmed-up-list``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def pre_warmed_domains(
    *,
    extensions: list[str] | None = None,
    search: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Fetch available pre-warmed-up domains ready for DFY ordering."""
    payload = build_payload(extra=extra, extensions=extensions, search=search)
    return get_client(client).post(
        "/dfy-email-account-orders/domains/pre-warmed-up-list",
        json=payload,
    )
