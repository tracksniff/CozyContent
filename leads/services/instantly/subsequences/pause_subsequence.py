"""Instantly API v2: Pause Subsequence (``POST /api/v2/subsequences/{id}/pause``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def pause_subsequence(
    subsequence_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Pause an active subsequence."""
    return get_client(client).post(
        f"/subsequences/{encode_path_segment(subsequence_id)}/pause"
    )
