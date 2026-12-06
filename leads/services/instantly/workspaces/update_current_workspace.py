"""Instantly API v2: Update Current Workspace (``PATCH /api/v2/workspaces/current``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def update_current_workspace(
    *,
    name: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update settings (such as name) on the current workspace."""
    payload = build_payload(extra=extra, name=name)
    return get_client(client).patch("/workspaces/current", json=payload)
