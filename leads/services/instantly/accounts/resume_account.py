"""Instantly API v2: Resume Account (``POST /api/v2/accounts/{email}/resume``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def resume_account(
    email: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Resume sending for a paused email account."""
    return get_client(client).post(f"/accounts/{encode_path_segment(email)}/resume")
