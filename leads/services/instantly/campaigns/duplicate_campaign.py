"""Instantly API v2: Duplicate Campaign (``POST /api/v2/campaigns/{id}/duplicate``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def duplicate_campaign(
    campaign_id: str,
    *,
    name: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Duplicate an existing campaign."""
    payload = build_payload(extra=extra, name=name) or None
    return get_client(client).post(
        f"/campaigns/{encode_path_segment(campaign_id)}/duplicate",
        json=payload,
    )
