"""Instantly API v2: Delete Workspace Member (``DELETE /api/v2/workspace-members/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_workspace_member(
    member_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Remove a member from the workspace."""
    return get_client(client).delete(
        f"/workspace-members/{encode_path_segment(member_id)}"
    )
