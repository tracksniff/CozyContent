"""Instantly API v2: Create Subsequence (``POST /api/v2/subsequences``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_subsequence(
    parent_campaign: str,
    name: str,
    conditions: dict[str, Any],
    sequences: list[dict[str, Any]],
    *,
    subsequence_schedule: dict[str, Any] | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create a conditional follow-up subsequence under a parent campaign."""
    payload = build_payload(
        extra=extra,
        parent_campaign=parent_campaign,
        name=name,
        conditions=conditions,
        sequences=sequences,
        subsequence_schedule=subsequence_schedule,
    )
    return get_client(client).post("/subsequences", json=payload)
