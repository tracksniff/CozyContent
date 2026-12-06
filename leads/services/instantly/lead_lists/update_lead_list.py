"""Instantly API v2: Update Lead List (``PATCH /api/v2/lead-lists/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_lead_list(
    list_id: str,
    *,
    name: str | None = None,
    has_enrichment_task: bool | None = None,
    owned_by: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update a lead list's name or properties."""
    payload = build_payload(
        extra=extra,
        name=name,
        has_enrichment_task=has_enrichment_task,
        owned_by=owned_by,
    )
    return get_client(client).patch(
        f"/lead-lists/{encode_path_segment(list_id)}",
        json=payload,
    )
