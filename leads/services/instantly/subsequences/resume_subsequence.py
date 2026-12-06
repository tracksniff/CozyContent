"""Instantly API v2: Resume Subsequence (``POST /api/v2/subsequences/{id}/resume``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def resume_subsequence(
    subsequence_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Resume a paused subsequence."""
    return get_client(client).post(
        f"/subsequences/{encode_path_segment(subsequence_id)}/resume"
    )
