"""Instantly API v2: Download Block List CSV (``GET /api/v2/block-lists-entries/download``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def download_block_list(
    *,
    search: str | None = None,
    domains_only: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> str:
    """Download workspace block list entries as CSV text."""
    params = build_payload(extra=extra, search=search, domains_only=domains_only) or None
    return get_client(client).get_text("/block-lists-entries/download", params=params)
