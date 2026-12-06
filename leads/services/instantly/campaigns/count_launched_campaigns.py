"""Instantly API v2: Count Launched Campaigns (``GET /api/v2/campaigns/count-launched``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, get_client


def count_launched_campaigns(
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Return the count of active/launched campaigns in the workspace."""
    return get_client(client).get("/campaigns/count-launched")
