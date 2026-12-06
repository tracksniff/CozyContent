"""Instantly API v2: Delete Block List Entry (``DELETE /api/v2/block-lists-entries/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_block_list_entry(
    entry_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete a single block list entry by ID."""
    return get_client(client).delete(
        f"/block-lists-entries/{encode_path_segment(entry_id)}"
    )
