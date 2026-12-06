"""Instantly API v2: Toggle Tag Resource (``POST /api/v2/custom-tags/toggle-resource``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def toggle_tag_resource(
    tag_ids: list[str],
    resource_ids: list[str],
    resource_type: int,
    assign: bool,
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Assign or unassign custom tags on accounts (1) or campaigns (2)."""
    payload = build_payload(
        extra=extra,
        tag_ids=tag_ids,
        resource_ids=resource_ids,
        resource_type=resource_type,
        assign=assign,
    )
    return get_client(client).post("/custom-tags/toggle-resource", json=payload)
