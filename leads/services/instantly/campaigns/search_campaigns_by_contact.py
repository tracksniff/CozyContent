"""Instantly API v2: Search Campaigns by Contact (``GET /api/v2/campaigns/search-by-contact``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def search_campaigns_by_contact(
    search: str,
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> Any:
    """Find campaigns containing a lead matching the given email/search string."""
    params = build_payload(extra=extra, search=search)
    return get_client(client).get("/campaigns/search-by-contact", params=params)
