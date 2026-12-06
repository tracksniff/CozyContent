"""Instantly API v2: Get Lead (``GET /api/v2/leads/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_lead(
    lead_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single lead record by its UUID."""
    return get_client(client).get(f"/leads/{encode_path_segment(lead_id)}")
