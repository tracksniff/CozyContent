"""Instantly API v2: Export Campaign (``POST /api/v2/campaigns/{id}/export``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def export_campaign(
    campaign_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Export a campaign's full configuration to JSON."""
    return get_client(client).post(f"/campaigns/{encode_path_segment(campaign_id)}/export")
