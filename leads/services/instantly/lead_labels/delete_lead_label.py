"""Instantly API v2: Delete Lead Label (``DELETE /api/v2/lead-labels/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def delete_lead_label(
    label_id: str,
    *,
    reassigned_status: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete a lead label (triggers background reassignment job)."""
    payload = build_payload(extra=extra, reassigned_status=reassigned_status) or None
    return get_client(client).delete(
        f"/lead-labels/{encode_path_segment(label_id)}",
        json=payload,
    )
