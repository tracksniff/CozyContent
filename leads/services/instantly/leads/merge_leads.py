"""Instantly API v2: Merge Leads (``POST /api/v2/leads/merge``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def merge_leads(
    lead_id: str,
    destination_lead_id: str,
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Merge a source lead into a destination lead record."""
    payload = build_payload(
        extra=extra,
        lead_id=lead_id,
        destination_lead_id=destination_lead_id,
    )
    return get_client(client).post("/leads/merge", json=payload)
