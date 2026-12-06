"""Instantly API v2: List API Keys (``GET /api/v2/api-keys``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_api_keys(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List API keys configured for the workspace."""
    params = build_payload(extra=extra, limit=limit, starting_after=starting_after)
    return get_client(client).get("/api-keys", params=params)
