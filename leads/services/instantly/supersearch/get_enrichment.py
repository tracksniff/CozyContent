"""Instantly API v2: Get SuperSearch Enrichment (``GET /api/v2/supersearch-enrichment/{resource_id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_enrichment(
    resource_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve enrichment details for a campaign or lead list resource."""
    return get_client(client).get(
        f"/supersearch-enrichment/{encode_path_segment(resource_id)}"
    )
