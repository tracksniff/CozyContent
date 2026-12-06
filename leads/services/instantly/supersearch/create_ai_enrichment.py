"""Instantly API v2: Create AI Enrichment (``POST /api/v2/supersearch-enrichment/ai``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_ai_enrichment(
    resource_id: str,
    prompt: str,
    output_column: str,
    *,
    resource_type: int | None = None,
    model_version: str | None = None,
    overwrite: bool | None = None,
    auto_update: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create an AI enrichment column/prompt for a campaign or list."""
    payload = build_payload(
        extra=extra,
        resource_id=resource_id,
        prompt=prompt,
        output_column=output_column,
        resource_type=resource_type,
        model_version=model_version,
        overwrite=overwrite,
        auto_update=auto_update,
    )
    return get_client(client).post("/supersearch-enrichment/ai", json=payload)
