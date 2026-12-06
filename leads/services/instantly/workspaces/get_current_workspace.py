"""Instantly API v2: Get Current Workspace (``GET /api/v2/workspaces/current``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, get_client


def get_current_workspace(
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve metadata for the currently authenticated Instantly workspace."""
    return get_client(client).get("/workspaces/current")
