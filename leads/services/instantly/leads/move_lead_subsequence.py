"""Instantly API v2: Move Lead to Subsequence (``POST /api/v2/leads/subsequence/move``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def move_lead_subsequence(
    id: str,  # noqa: A002 - matches Instantly API v2 field name
    subsequence_id: str,
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Move a lead into a target campaign subsequence."""
    payload = build_payload(extra=extra, id=id, subsequence_id=subsequence_id)
    return get_client(client).post("/leads/subsequence/move", json=payload)
