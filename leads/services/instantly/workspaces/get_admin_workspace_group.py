"""Instantly API v2: Get Admin Workspace Group (``GET /api/v2/workspace-group-members/admin``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, get_client


def get_admin_workspace_group(
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve the admin workspace details for a sub-workspace."""
    return get_client(client).get("/workspace-group-members/admin")
