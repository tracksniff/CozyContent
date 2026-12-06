"""Instantly API v2: Count Unread Emails (``GET /api/v2/emails/unread/count``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, get_client


def get_unread_count(
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Return the count of unread emails in the Unibox."""
    return get_client(client).get("/emails/unread/count")
