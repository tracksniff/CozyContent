"""Instantly API v2: Count Leads from SuperSearch (``POST /api/v2/supersearch-enrichment/count-leads-from-supersearch``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def count_leads_from_supersearch(
    search_filters: dict[str, Any],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Count matching leads in SuperSearch before spending enrichment credits."""
    payload = build_payload(extra=extra, search_filters=search_filters)
    return get_client(client).post(
        "/supersearch-enrichment/count-leads-from-supersearch",
        json=payload,
    )
