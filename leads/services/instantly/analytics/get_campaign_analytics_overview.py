"""Instantly API v2: Get Campaign Analytics Overview (``GET /api/v2/campaigns/analytics/overview``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def get_campaign_analytics_overview(
    *,
    id: str | None = None,  # noqa: A002
    ids: list[str] | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    campaign_status: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve aggregated analytics overview across campaigns."""
    params = build_payload(
        extra=extra,
        id=id,
        ids=ids,
        start_date=start_date,
        end_date=end_date,
        campaign_status=campaign_status,
    )
    return get_client(client).get("/campaigns/analytics/overview", params=params)
