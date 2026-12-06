"""Instantly API v2: Update Campaign (``PATCH /api/v2/campaigns/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_campaign(
    campaign_id: str,
    *,
    name: str | None = None,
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
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Partially update an existing campaign's configuration, schedule, or sequences."""
    payload = build_payload(
        extra=extra,
        name=name,
        campaign_schedule=campaign_schedule,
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
    )
    return get_client(client).patch(
        f"/campaigns/{encode_path_segment(campaign_id)}",
        json=payload,
    )
