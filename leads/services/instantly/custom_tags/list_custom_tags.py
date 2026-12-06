"""Instantly API v2: List Custom Tags (``GET /api/v2/custom-tags``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_custom_tags(
    *,
    limit: int = 50,
    starting_after: str | None = None,
    search: str | None = None,
    resource_ids: str | None = None,
    tag_ids: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List custom tags in the workspace."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        search=search,
        resource_ids=resource_ids,
        tag_ids=tag_ids,
    )
    return get_client(client).get("/custom-tags", params=params)
