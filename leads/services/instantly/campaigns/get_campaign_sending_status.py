"""Instantly API v2: Get Campaign Sending Status (``GET /api/v2/campaigns/{id}/sending-status``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def get_campaign_sending_status(
    campaign_id: str,
    *,
    with_ai_summary: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve live sending diagnostics and status for a campaign."""
    params = build_payload(extra=extra, with_ai_summary=with_ai_summary) or None
    return get_client(client).get(
        f"/campaigns/{encode_path_segment(campaign_id)}/sending-status",
        params=params,
    )
