"""Instantly API v2: Delete Subsequence (``DELETE /api/v2/subsequences/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_subsequence(
    subsequence_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete a subsequence by UUID."""
    return get_client(client).delete(f"/subsequences/{encode_path_segment(subsequence_id)}")
