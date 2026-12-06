"""Instantly API v2: Create Lead Label (``POST /api/v2/lead-labels``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_lead_label(
    label: str,
    interest_status_label: str,
    *,
    description: str | None = None,
    use_with_ai: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create a custom lead interest label."""
    payload = build_payload(
        extra=extra,
        label=label,
        interest_status_label=interest_status_label,
        description=description,
        use_with_ai=use_with_ai,
    )
    return get_client(client).post("/lead-labels", json=payload)
