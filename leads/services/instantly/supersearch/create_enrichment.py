"""Instantly API v2: Create SuperSearch Enrichment (``POST /api/v2/supersearch-enrichment``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_enrichment(
    resource_id: str,
    type: str,  # noqa: A002
    *,
    resource_type: int | None = None,
    limit: int | None = None,
    auto_update: bool | None = None,
    skip_rows_without_email: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create an enrichment configuration for a campaign or lead list."""
    payload = build_payload(
        extra=extra,
        resource_id=resource_id,
        type=type,
        resource_type=resource_type,
        limit=limit,
        auto_update=auto_update,
        skip_rows_without_email=skip_rows_without_email,
    )
    return get_client(client).post("/supersearch-enrichment", json=payload)
