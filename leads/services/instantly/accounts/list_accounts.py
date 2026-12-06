"""Instantly API v2: List Accounts (``GET /api/v2/accounts``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def list_accounts(
    *,
    limit: int = 25,
    starting_after: str | None = None,
    search: str | None = None,
    status: int | None = None,
    provider_code: int | None = None,
    tag_ids: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """List sending email accounts with optional filtering and pagination."""
    params = build_payload(
        extra=extra,
        limit=limit,
        starting_after=starting_after,
        search=search,
        status=status,
        provider_code=provider_code,
        tag_ids=tag_ids,
    )
    return get_client(client).get("/accounts", params=params)
