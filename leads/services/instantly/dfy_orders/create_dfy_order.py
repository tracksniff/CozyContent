"""Instantly API v2: Create DFY Email Account Order (``POST /api/v2/dfy-email-account-orders``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_dfy_order(
    items: list[dict[str, Any]],
    *,
    order_type: str | None = None,
    simulation: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Place a Done-For-You (DFY) email account & domain order."""
    payload = build_payload(
        extra=extra,
        items=items,
        order_type=order_type,
        simulation=simulation,
    )
    return get_client(client).post("/dfy-email-account-orders", json=payload)
