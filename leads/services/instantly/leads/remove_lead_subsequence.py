"""Instantly API v2: Remove Lead from Subsequence (``POST /api/v2/leads/subsequence/remove``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def remove_lead_subsequence(
    id: str,  # noqa: A002 - matches Instantly API v2 field name
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Remove a lead from its current subsequence."""
    payload = build_payload(extra=extra, id=id)
    return get_client(client).post("/leads/subsequence/remove", json=payload)
