"""Instantly API v2: List Account-Campaign Mappings (``GET /api/v2/account-campaign-mappings/{email}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def list_account_campaign_mappings(
    email: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve campaigns mapped to a specific sending email account."""
    return get_client(client).get(
        f"/account-campaign-mappings/{encode_path_segment(email)}"
    )
