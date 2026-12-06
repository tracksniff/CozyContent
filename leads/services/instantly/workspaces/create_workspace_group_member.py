"""Instantly API v2: Create Workspace Group Member (``POST /api/v2/workspace-group-members``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_workspace_group_member(
    sub_workspace_id: str,
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Add a sub-workspace to the workspace group."""
    payload = build_payload(extra=extra, sub_workspace_id=sub_workspace_id)
    return get_client(client).post("/workspace-group-members", json=payload)
