"""Instantly API v2: Update Lead Interest Status (``POST /api/v2/leads/update-interest-status``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def update_lead_interest_status(
    lead_email: str,
    interest_value: int | None = None,
    *,
    campaign_id: str | None = None,
    list_id: str | None = None,
    ai_interest_value: int | None = None,
    disable_auto_interest: bool | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update the interest status label value for a lead."""
    payload = build_payload(
        extra=extra,
        lead_email=lead_email,
        interest_value=interest_value,
        campaign_id=campaign_id,
        list_id=list_id,
        ai_interest_value=ai_interest_value,
        disable_auto_interest=disable_auto_interest,
    )
    return get_client(client).post("/leads/update-interest-status", json=payload)
