"""Instantly API v2: Update Workspace Member (``PATCH /api/v2/workspace-members/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_workspace_member(
    member_id: str,
    *,
    role: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update a workspace member's role or permissions."""
    payload = build_payload(extra=extra, role=role)
    return get_client(client).patch(
        f"/workspace-members/{encode_path_segment(member_id)}",
        json=payload,
    )
