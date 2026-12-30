"""Instantly API v2: Create Campaign (``POST /api/v2/campaigns``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_campaign(
    name: str,
    *,
    campaign_schedule: dict[str, Any] | None = None,
    sequences: list[dict[str, Any]] | None = None,
    email_list: list[str] | None = None,
    daily_limit: int | None = None,
    daily_max_leads: int | None = None,
    email_gap: int | None = None,
    random_wait_max: int | None = None,
    stop_on_reply: bool | None = None,
    stop_on_auto_reply: bool | None = None,
    stop_for_company: bool | None = None,
    link_tracking: bool | None = None,
    open_tracking: bool | None = None,
    text_only: bool | None = None,
    first_email_text_only: bool | None = None,
    prioritize_new_leads: bool | None = None,
    is_evergreen: bool | None = None,
    pl_value: float | None = None,
    email_tag_list: list[str] | None = None,
    auto_variant_select: dict[str, Any] | None = None,
    match_lead_esp: bool | None = None,
    insert_unsubscribe_header: bool | None = None,
    allow_risky_contacts: bool | None = None,
    disable_bounce_protect: bool | None = None,
    cc_list: list[str] | None = None,
    bcc_list: list[str] | None = None,
    organization: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create a new campaign in Instantly."""
    default_schedule = campaign_schedule or {
        "schedules": [
            {
                "name": "Default Schedule",
                "timing": {"from": "09:00", "to": "17:00"},
                "days": {
                    "0": False,
                    "1": True,
                    "2": True,
                    "3": True,
                    "4": True,
                    "5": True,
                    "6": False,
                },
                # Instantly API v2 rejects "Europe/London"; Europe/Isle_of_Man is the UK GMT/BST enum value.
                "timezone": "Europe/Isle_of_Man",
            }
        ]
    }
    payload = build_payload(
        extra=extra,
        name=name,
        campaign_schedule=default_schedule,
        sequences=sequences,
        email_list=email_list,
        daily_limit=daily_limit,
        daily_max_leads=daily_max_leads,
        email_gap=email_gap,
        random_wait_max=random_wait_max,
        stop_on_reply=stop_on_reply,
        stop_on_auto_reply=stop_on_auto_reply,
        stop_for_company=stop_for_company,
        link_tracking=link_tracking,
        open_tracking=open_tracking,
        text_only=text_only,
        first_email_text_only=first_email_text_only,
        prioritize_new_leads=prioritize_new_leads,
        is_evergreen=is_evergreen,
        pl_value=pl_value,
        email_tag_list=email_tag_list,
        auto_variant_select=auto_variant_select,
        match_lead_esp=match_lead_esp,
        insert_unsubscribe_header=insert_unsubscribe_header,
        allow_risky_contacts=allow_risky_contacts,
        disable_bounce_protect=disable_bounce_protect,
        cc_list=cc_list,
        bcc_list=bcc_list,
        organization=organization,
    )
    return get_client(client).post("/campaigns", json=payload)
