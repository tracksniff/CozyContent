"""Instantly API v2: Activate Campaign (``POST /api/v2/campaigns/{id}/activate``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def activate_campaign(
    campaign_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Start or resume a campaign."""
    return get_client(client).post(f"/campaigns/{encode_path_segment(campaign_id)}/activate")
