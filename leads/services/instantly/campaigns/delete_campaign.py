"""Instantly API v2: Delete Campaign (``DELETE /api/v2/campaigns/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_campaign(
    campaign_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete a campaign permanently by its UUID."""
    return get_client(client).delete(f"/campaigns/{encode_path_segment(campaign_id)}")
