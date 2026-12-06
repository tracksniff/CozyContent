"""Instantly API v2: List DFY Email Account Orders (``GET /api/v2/dfy-email-account-orders``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_dfy_orders(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    with_accounts: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List DFY email account orders."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        with_accounts=with_accounts,
    )
    return get_client(client).get("/dfy-email-account-orders", params=params)
