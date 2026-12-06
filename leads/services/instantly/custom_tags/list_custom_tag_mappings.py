"""Instantly API v2: List Custom Tag Mappings (``GET /api/v2/custom-tag-mappings``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_custom_tag_mappings(
    *,
    limit: int = 50,
    starting_after: str | None = None,
    resource_ids: str | None = None,
    tag_ids: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List mappings between custom tags and campaigns/accounts."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        resource_ids=resource_ids,
        tag_ids=tag_ids,
    )
    return get_client(client).get("/custom-tag-mappings", params=params)
