"""Instantly API v2: Create Custom Tag (``POST /api/v2/custom-tags``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_custom_tag(
    label: str,
    *,
    description: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create a custom tag for campaigns or email accounts."""
    payload = build_payload(extra=extra, label=label, description=description)
    return get_client(client).post("/custom-tags", json=payload)
