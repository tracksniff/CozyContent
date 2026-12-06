"""Instantly API v2: Update Subsequence (``PATCH /api/v2/subsequences/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_subsequence(
    subsequence_id: str,
    *,
    name: str | None = None,
    conditions: dict[str, Any] | None = None,
    sequences: list[dict[str, Any]] | None = None,
    subsequence_schedule: dict[str, Any] | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update a subsequence's name, conditions, schedule, or steps."""
    payload = build_payload(
        extra=extra,
        name=name,
        conditions=conditions,
        sequences=sequences,
        subsequence_schedule=subsequence_schedule,
    )
    return get_client(client).patch(
        f"/subsequences/{encode_path_segment(subsequence_id)}",
        json=payload,
    )
