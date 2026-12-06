"""Instantly API v2: List DFY Ordered Email Accounts (``GET /api/v2/dfy-email-account-orders/accounts``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_dfy_order_accounts(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    order_id: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List DFY ordered email accounts."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        order_id=order_id,
    )
    return get_client(client).get("/dfy-email-account-orders/accounts", params=params)
