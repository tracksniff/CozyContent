"""Instantly API v2: Create Lead List (``POST /api/v2/lead-lists``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_lead_list(
    name: str,
    *,
    has_enrichment_task: bool | None = None,
    owned_by: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create a new lead list."""
    payload = build_payload(
        extra=extra,
        name=name,
        has_enrichment_task=has_enrichment_task,
        owned_by=owned_by,
    )
    return get_client(client).post("/lead-lists", json=payload)
