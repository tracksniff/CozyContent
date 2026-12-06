"""Instantly API v2: Delete Account (``DELETE /api/v2/accounts/{email}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_account(
    email: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Remove a sending email account from the workspace."""
    return get_client(client).delete(f"/accounts/{encode_path_segment(email)}")
