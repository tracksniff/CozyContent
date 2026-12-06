"""Instantly API v2: Delete Lead (``DELETE /api/v2/leads/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_lead(
    lead_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete a single lead by its UUID."""
    return get_client(client).delete(f"/leads/{encode_path_segment(lead_id)}")
