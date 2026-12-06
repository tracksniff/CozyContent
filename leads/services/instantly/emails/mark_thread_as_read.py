"""Instantly API v2: Mark Thread as Read (``POST /api/v2/emails/threads/{thread_id}/mark-as-read``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def mark_thread_as_read(
    thread_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Mark every message in an email thread as read."""
    return get_client(client).post(
        f"/emails/threads/{encode_path_segment(thread_id)}/mark-as-read"
    )
