"""Instantly API v2: Delete Lead List (``DELETE /api/v2/lead-lists/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_lead_list(
    list_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete a lead list by UUID."""
    return get_client(client).delete(f"/lead-lists/{encode_path_segment(list_id)}")
