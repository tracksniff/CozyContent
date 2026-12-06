"""Instantly API v2: Get Lead List (``GET /api/v2/lead-lists/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_lead_list(
    list_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single lead list by UUID."""
    return get_client(client).get(f"/lead-lists/{encode_path_segment(list_id)}")
