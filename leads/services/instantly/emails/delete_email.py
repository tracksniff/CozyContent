"""Instantly API v2: Delete Email (``DELETE /api/v2/emails/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_email(
    email_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete an email message by ID."""
    return get_client(client).delete(f"/emails/{encode_path_segment(email_id)}")
