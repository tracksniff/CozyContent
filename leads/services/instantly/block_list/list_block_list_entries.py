"""Instantly API v2: List Block List Entries (``GET /api/v2/block-lists-entries``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_block_list_entries(
    *,
    limit: int = 50,
    starting_after: str | None = None,
    search: str | None = None,
    domains_only: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List block list entries with optional search and domain-only filter."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        search=search,
        domains_only=domains_only,
    )
    return get_client(client).get("/block-lists-entries", params=params)
