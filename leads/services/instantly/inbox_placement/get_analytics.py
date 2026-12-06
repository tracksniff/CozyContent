"""Instantly API v2: Get Inbox Placement Analytics Item (``GET /api/v2/inbox-placement-analytics/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_inbox_placement_analytics(
    analytics_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single inbox placement analytics record by UUID."""
    return get_client(client).get(
        f"/inbox-placement-analytics/{encode_path_segment(analytics_id)}"
    )
