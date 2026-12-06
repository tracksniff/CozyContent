"""Instantly API v2: Create API Key (``POST /api/v2/api-keys``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_api_key(
    name: str,
    scopes: list[str],
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create a new scoped Instantly API v2 key."""
    payload = build_payload(extra=extra, name=name, scopes=scopes)
    return get_client(client).post("/api-keys", json=payload)
