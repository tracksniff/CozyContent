"""Instantly API v2: Get Custom Tag (``GET /api/v2/custom-tags/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_custom_tag(
    tag_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single custom tag by UUID."""
    return get_client(client).get(f"/custom-tags/{encode_path_segment(tag_id)}")
