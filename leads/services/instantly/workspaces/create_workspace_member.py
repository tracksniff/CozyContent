"""Instantly API v2: Create Workspace Member (``POST /api/v2/workspace-members``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_workspace_member(
    email: str,
    role: str,
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Invite or add a member to the current workspace."""
    payload = build_payload(extra=extra, email=email, role=role)
    return get_client(client).post("/workspace-members", json=payload)
