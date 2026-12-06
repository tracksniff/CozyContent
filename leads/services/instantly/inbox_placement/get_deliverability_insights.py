"""Instantly API v2: Inbox Placement Deliverability Insights (``POST /api/v2/inbox-placement-analytics/deliverability-insights``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def get_deliverability_insights(
    test_id: str,
    *,
    date_from: str | None = None,
    date_to: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Retrieve deliverability insights and recommendations for an inbox placement test."""
    payload = build_payload(
        extra=extra,
        test_id=test_id,
        date_from=date_from,
        date_to=date_to,
    )
    return get_client(client).post(
        "/inbox-placement-analytics/deliverability-insights",
        json=payload,
    )
