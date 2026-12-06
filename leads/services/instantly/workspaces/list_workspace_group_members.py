"""Instantly API v2: List Workspace Group Members (``GET /api/v2/workspace-group-members``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_workspace_group_members(
    *,
    limit: int = 50,
    starting_after: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List sub-workspaces in the agency workspace group."""
    params = build_payload(extra=extra, limit=limit, starting_after=starting_after)
    return get_client(client).get("/workspace-group-members", params=params)
