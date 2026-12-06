"""Instantly API v2: Add Campaign Variables (``POST /api/v2/campaigns/{id}/variables``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def add_campaign_variables(
    campaign_id: str,
    variables: list[str] | dict[str, Any],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Add custom variables to a campaign."""
    payload = build_payload(extra=extra, variables=variables)
    return get_client(client).post(
        f"/campaigns/{encode_path_segment(campaign_id)}/variables",
        json=payload,
    )
