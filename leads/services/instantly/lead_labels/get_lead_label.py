"""Instantly API v2: Get Lead Label (``GET /api/v2/lead-labels/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_lead_label(
    label_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single lead label by ID."""
    return get_client(client).get(f"/lead-labels/{encode_path_segment(label_id)}")
