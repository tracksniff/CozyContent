"""Instantly API v2: Enrich Leads from SuperSearch (``POST /api/v2/supersearch-enrichment/enrich-leads-from-supersearch``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def enrich_leads_from_supersearch(
    search_filters: dict[str, Any],
    *,
    limit: int | None = None,
    work_email_enrichment: bool | None = None,
    fully_enriched_profile: bool | None = None,
    list_name: str | None = None,
    resource_id: str | None = None,
    resource_type: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Source and enrich leads directly from SuperSearch into a list or campaign."""
    payload = build_payload(
        extra=extra,
        search_filters=search_filters,
        limit=limit,
        work_email_enrichment=work_email_enrichment,
        fully_enriched_profile=fully_enriched_profile,
        list_name=list_name,
        resource_id=resource_id,
        resource_type=resource_type,
    )
    return get_client(client).post(
        "/supersearch-enrichment/enrich-leads-from-supersearch",
        json=payload,
    )
