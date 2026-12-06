"""Instantly API v2: Update SuperSearch Enrichment Settings (``PATCH /api/v2/supersearch-enrichment/{resource_id}/settings``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_enrichment_settings(
    resource_id: str,
    *,
    auto_update: bool | None = None,
    skip_rows_without_email: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update enrichment settings for a campaign or lead list."""
    payload = build_payload(
        extra=extra,
        auto_update=auto_update,
        skip_rows_without_email=skip_rows_without_email,
    )
    return get_client(client).patch(
        f"/supersearch-enrichment/{encode_path_segment(resource_id)}/settings",
        json=payload,
    )
