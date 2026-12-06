"""Instantly API v2: Update Lead (``PATCH /api/v2/leads/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_lead(
    lead_id: str,
    *,
    first_name: str | None = None,
    last_name: str | None = None,
    company_name: str | None = None,
    phone: str | None = None,
    website: str | None = None,
    personalization: str | None = None,
    lt_interest_status: int | None = None,
    pl_value_lead: float | None = None,
    assigned_to: str | None = None,
    custom_variables: dict[str, Any] | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Partially update an existing lead by its UUID."""
    payload = build_payload(
        extra=extra,
        first_name=first_name,
        last_name=last_name,
        company_name=company_name,
        phone=phone,
        website=website,
        personalization=personalization,
        lt_interest_status=lt_interest_status,
        pl_value_lead=pl_value_lead,
        assigned_to=assigned_to,
        custom_variables=custom_variables,
    )
    return get_client(client).patch(
        f"/leads/{encode_path_segment(lead_id)}",
        json=payload,
    )
