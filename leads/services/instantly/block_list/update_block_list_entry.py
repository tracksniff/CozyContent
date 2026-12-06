"""Instantly API v2: Update Block List Entry (``PATCH /api/v2/block-lists-entries/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_block_list_entry(
    entry_id: str,
    *,
    bl_value: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update an existing block list entry."""
    payload = build_payload(extra=extra, bl_value=bl_value)
    return get_client(client).patch(
        f"/block-lists-entries/{encode_path_segment(entry_id)}",
        json=payload,
    )
