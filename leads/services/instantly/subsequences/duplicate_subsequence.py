"""Instantly API v2: Duplicate Subsequence (``POST /api/v2/subsequences/{id}/duplicate``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def duplicate_subsequence(
    subsequence_id: str,
    *,
    name: str | None = None,
    parent_campaign: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Duplicate an existing subsequence."""
    payload = build_payload(
        extra=extra,
        name=name,
        parent_campaign=parent_campaign,
    ) or None
    return get_client(client).post(
        f"/subsequences/{encode_path_segment(subsequence_id)}/duplicate",
        json=payload,
    )
