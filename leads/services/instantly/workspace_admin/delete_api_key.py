"""Instantly API v2: Delete API Key (``DELETE /api/v2/api-keys/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_api_key(
    api_key_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Revoke/delete an API key by UUID."""
    return get_client(client).delete(f"/api-keys/{encode_path_segment(api_key_id)}")
