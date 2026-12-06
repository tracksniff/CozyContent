"""Instantly API v2: Bulk Delete Block List Entries (``POST /api/v2/block-lists-entries/bulk-delete``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def bulk_delete_block_list_entries(
    ids: list[str],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Bulk delete block list entries by ID."""
    payload = build_payload(extra=extra, ids=ids)
    return get_client(client).post("/block-lists-entries/bulk-delete", json=payload)
