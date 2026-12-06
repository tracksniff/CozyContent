"""Instantly API v2: Get AI Enrichment In-Progress Status (``GET /api/v2/supersearch-enrichment/ai/{resource_id}/in-progress``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_ai_enrichment_in_progress(
    resource_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Check whether AI enrichment is currently running for a resource."""
    return get_client(client).get(
        f"/supersearch-enrichment/ai/{encode_path_segment(resource_id)}/in-progress"
    )
