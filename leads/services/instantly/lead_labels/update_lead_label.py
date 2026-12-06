"""Instantly API v2: Update Lead Label (``PATCH /api/v2/lead-labels/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_lead_label(
    label_id: str,
    *,
    label: str | None = None,
    interest_status_label: str | None = None,
    description: str | None = None,
    use_with_ai: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update an existing lead label."""
    payload = build_payload(
        extra=extra,
        label=label,
        interest_status_label=interest_status_label,
        description=description,
        use_with_ai=use_with_ai,
    )
    return get_client(client).patch(
        f"/lead-labels/{encode_path_segment(label_id)}",
        json=payload,
    )
