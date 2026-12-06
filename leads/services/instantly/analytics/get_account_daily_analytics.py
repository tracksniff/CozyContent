"""Instantly API v2: Get Account Daily Analytics (``GET /api/v2/accounts/analytics/daily``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def get_account_daily_analytics(
    *,
    emails: list[str] | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Retrieve daily sending/bounce analytics for email accounts."""
    params = build_payload(
        extra=extra,
        emails=emails,
        start_date=start_date,
        end_date=end_date,
    )
    return get_client(client).get("/accounts/analytics/daily", params=params)
