"""Instantly API v2: Pause Account (``POST /api/v2/accounts/{email}/pause``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def pause_account(
    email: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Pause sending for a specific email account."""
    return get_client(client).post(f"/accounts/{encode_path_segment(email)}/pause")
