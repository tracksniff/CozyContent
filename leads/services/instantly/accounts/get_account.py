"""Instantly API v2: Get Account (``GET /api/v2/accounts/{email}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_account(
    email: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Get details and status for a specific sending email account."""
    return get_client(client).get(f"/accounts/{encode_path_segment(email)}")
