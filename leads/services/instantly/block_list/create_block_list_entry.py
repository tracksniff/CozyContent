"""Instantly API v2: Create Block List Entry (``POST /api/v2/block-lists-entries``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_block_list_entry(
    bl_value: str,
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Add an email address or domain to the workspace block list."""
    payload = build_payload(extra=extra, bl_value=bl_value)
    return get_client(client).post("/block-lists-entries", json=payload)
