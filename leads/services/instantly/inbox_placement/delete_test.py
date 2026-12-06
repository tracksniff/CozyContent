"""Instantly API v2: Delete Inbox Placement Test (``DELETE /api/v2/inbox-placement-tests/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def delete_inbox_placement_test(
    test_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete an inbox placement test by UUID."""
    return get_client(client).delete(
        f"/inbox-placement-tests/{encode_path_segment(test_id)}"
    )
