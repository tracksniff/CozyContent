"""Instantly API v2: Pause Campaign (``POST /api/v2/campaigns/{id}/pause``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def pause_campaign(
    campaign_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Pause an active campaign."""
    return get_client(client).post(f"/campaigns/{encode_path_segment(campaign_id)}/pause")
