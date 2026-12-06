"""Instantly API v2: Update Custom Tag (``PATCH /api/v2/custom-tags/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_custom_tag(
    tag_id: str,
    *,
    label: str | None = None,
    description: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update a custom tag's label or description."""
    payload = build_payload(extra=extra, label=label, description=description)
    return get_client(client).patch(
        f"/custom-tags/{encode_path_segment(tag_id)}",
        json=payload,
    )
