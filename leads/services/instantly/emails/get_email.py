"""Instantly API v2: Get Email (``GET /api/v2/emails/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_email(
    email_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single email message by ID."""
    return get_client(client).get(f"/emails/{encode_path_segment(email_id)}")
