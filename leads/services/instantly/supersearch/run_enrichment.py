"""Instantly API v2: Run SuperSearch Enrichment (``POST /api/v2/supersearch-enrichment/run``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def run_enrichment(
    resource_id: str,
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Trigger enrichment execution on an existing resource."""
    payload = build_payload(extra=extra, resource_id=resource_id)
    return get_client(client).post("/supersearch-enrichment/run", json=payload)
