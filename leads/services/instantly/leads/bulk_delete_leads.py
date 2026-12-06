"""Instantly API v2: Bulk Delete Leads (``DELETE /api/v2/leads``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def bulk_delete_leads(
    *,
    campaign_id: str | None = None,
    list_id: str | None = None,
    ids: list[str] | None = None,
    delete_all_from_company: bool | None = None,
    limit: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Delete leads in bulk matching IDs, campaign_id, or list_id."""
    payload = build_payload(
        extra=extra,
        campaign_id=campaign_id,
        list_id=list_id,
        ids=ids,
        delete_all_from_company=delete_all_from_company,
        limit=limit,
    )
    return get_client(client).delete("/leads", json=payload)
