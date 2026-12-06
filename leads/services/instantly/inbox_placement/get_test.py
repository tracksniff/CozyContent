"""Instantly API v2: Get Inbox Placement Test (``GET /api/v2/inbox-placement-tests/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_inbox_placement_test(
    test_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve a single inbox placement test by UUID."""
    return get_client(client).get(
        f"/inbox-placement-tests/{encode_path_segment(test_id)}"
    )
