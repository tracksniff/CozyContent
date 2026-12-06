"""Instantly API v2: Get Campaign Analytics (``GET /api/v2/campaigns/analytics``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def get_campaign_analytics(
    *,
    id: str | None = None,  # noqa: A002
    ids: list[str] | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    exclude_total_leads_count: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Retrieve analytics metrics for one or more campaigns."""
    params = build_payload(
        extra=extra,
        id=id,
        ids=ids,
        start_date=start_date,
        end_date=end_date,
        exclude_total_leads_count=exclude_total_leads_count,
    )
    return get_client(client).get("/campaigns/analytics", params=params)
