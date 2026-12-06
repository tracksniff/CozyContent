"""Instantly API v2: Mark Account Fixed (``POST /api/v2/accounts/{email}/mark-fixed``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def mark_account_fixed(
    email: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Clear error flags on a flagged email account and reactivate it."""
    return get_client(client).post(f"/accounts/{encode_path_segment(email)}/mark-fixed")
