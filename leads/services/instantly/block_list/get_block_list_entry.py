"""Instantly API v2: Get Block List Entry (``GET /api/v2/block-lists-entries/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_block_list_entry(
    entry_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single block list entry by ID."""
    return get_client(client).get(
        f"/block-lists-entries/{encode_path_segment(entry_id)}"
    )
