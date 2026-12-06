"""Instantly API v2: Delete Workspace Group Member (``DELETE /api/v2/workspace-group-members/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_workspace_group_member(
    member_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Remove a sub-workspace from the workspace group."""
    return get_client(client).delete(
        f"/workspace-group-members/{encode_path_segment(member_id)}"
    )
