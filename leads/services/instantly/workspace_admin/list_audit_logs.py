"""Instantly API v2: List Audit Logs (``GET /api/v2/audit-logs``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_audit_logs(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    activity_type: int | None = None,
    search: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List security and administrative audit logs for the workspace."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        activity_type=activity_type,
        search=search,
    )
    return get_client(client).get("/audit-logs", params=params)
