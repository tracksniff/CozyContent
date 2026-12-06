"""Instantly API v2: Update Inbox Placement Test (``PATCH /api/v2/inbox-placement-tests/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_inbox_placement_test(
    test_id: str,
    *,
    name: str | None = None,
    status: int | None = None,
    schedule: dict[str, Any] | None = None,
    automations: list[dict[str, Any]] | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update an inbox placement test."""
    payload = build_payload(
        extra=extra,
        name=name,
        status=status,
        schedule=schedule,
        automations=automations,
    )
    return get_client(client).patch(
        f"/inbox-placement-tests/{encode_path_segment(test_id)}",
        json=payload,
    )
