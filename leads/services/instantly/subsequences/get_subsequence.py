"""Instantly API v2: Get Subsequence (``GET /api/v2/subsequences/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_subsequence(
    subsequence_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single campaign subsequence by UUID."""
    return get_client(client).get(f"/subsequences/{encode_path_segment(subsequence_id)}")
