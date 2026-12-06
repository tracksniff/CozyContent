"""Instantly API v2: Preview Leads from SuperSearch (``POST /api/v2/supersearch-enrichment/preview-leads-from-supersearch``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def preview_leads_from_supersearch(
    search_filters: dict[str, Any],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Preview sample leads matching SuperSearch filters."""
    payload = build_payload(extra=extra, search_filters=search_filters)
    return get_client(client).post(
        "/supersearch-enrichment/preview-leads-from-supersearch",
        json=payload,
    )
