"""Instantly API v2: Get Enrichment History (``GET /api/v2/supersearch-enrichment/history/{resource_id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_enrichment_history(
    resource_id: str,
    *,
    client: InstantlyClient | None = None,
) -> Any:
    """Retrieve enrichment execution history for a resource."""
    return get_client(client).get(
        f"/supersearch-enrichment/history/{encode_path_segment(resource_id)}"
    )
