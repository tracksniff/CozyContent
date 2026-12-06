"""Instantly API v2: List Workspace Members (``GET /api/v2/workspace-members``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_workspace_members(
    *,
    limit: int = 50,
    starting_after: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List team members in the current workspace."""
    params = build_payload(extra=extra, limit=limit, starting_after=starting_after)
    return get_client(client).get("/workspace-members", params=params)
