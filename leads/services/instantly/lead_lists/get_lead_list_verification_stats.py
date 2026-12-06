"""Instantly API v2: Get Lead List Verification Stats (``GET /api/v2/lead-lists/{id}/verification-stats``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_lead_list_verification_stats(
    list_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve email verification statistics for a lead list."""
    return get_client(client).get(
        f"/lead-lists/{encode_path_segment(list_id)}/verification-stats"
    )
