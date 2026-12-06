"""Instantly API v2: Delete Custom Tag (``DELETE /api/v2/custom-tags/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_custom_tag(
    tag_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete a custom tag by UUID."""
    return get_client(client).delete(f"/custom-tags/{encode_path_segment(tag_id)}")
