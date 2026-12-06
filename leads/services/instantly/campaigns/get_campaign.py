"""Instantly API v2: Get Campaign (``GET /api/v2/campaigns/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_campaign(
    campaign_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single campaign by its UUID."""
    return get_client(client).get(f"/campaigns/{encode_path_segment(campaign_id)}")
