"""Instantly API v2: Get Campaign Step Analytics (``GET /api/v2/campaigns/analytics/steps``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def get_campaign_step_analytics(
    *,
    campaign_id: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    include_opportunities_count: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Retrieve per-step and per-variant performance metrics for a campaign."""
    params = build_payload(
        extra=extra,
        campaign_id=campaign_id,
        start_date=start_date,
        end_date=end_date,
        include_opportunities_count=include_opportunities_count,
    )
    return get_client(client).get("/campaigns/analytics/steps", params=params)
