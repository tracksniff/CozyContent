"""Instantly API v2: List Background Jobs (``GET /api/v2/background-jobs``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_background_jobs(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    type: str | None = None,  # noqa: A002
    status: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List asynchronous background jobs in the workspace."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        type=type,
        status=status,
    )
    return get_client(client).get("/background-jobs", params=params)
