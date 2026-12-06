"""Instantly API v2: Get Campaign Daily Analytics (``GET /api/v2/campaigns/analytics/daily``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def get_campaign_daily_analytics(
    *,
    campaign_id: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    campaign_status: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Retrieve day-by-day campaign sending and engagement analytics."""
    params = build_payload(
        extra=extra,
        campaign_id=campaign_id,
        start_date=start_date,
        end_date=end_date,
        campaign_status=campaign_status,
    )
    return get_client(client).get("/campaigns/analytics/daily", params=params)
