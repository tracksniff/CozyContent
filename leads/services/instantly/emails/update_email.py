"""Instantly API v2: Update Email (``PATCH /api/v2/emails/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_email(
    email_id: str,
    *,
    is_unread: bool | None = None,
    reminder_ts: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update email state (e.g., unread flag or reminder timestamp)."""
    payload = build_payload(extra=extra, is_unread=is_unread, reminder_ts=reminder_ts)
    return get_client(client).patch(
        f"/emails/{encode_path_segment(email_id)}",
        json=payload,
    )
