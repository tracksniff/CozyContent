"""Instantly API v2: Inbox Placement Stats by Test ID (``POST /api/v2/inbox-placement-analytics/stats-by-test-id``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def get_stats_by_test(
    test_ids: list[str],
    *,
    date_from: str | None = None,
    date_to: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Get aggregated inbox placement statistics for one or more test IDs."""
    payload = build_payload(
        extra=extra,
        test_ids=test_ids,
        date_from=date_from,
        date_to=date_to,
    )
    return get_client(client).post(
        "/inbox-placement-analytics/stats-by-test-id",
        json=payload,
    )
