"""Instantly API v2: Reply to Email (``POST /api/v2/emails/reply``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def reply_email(
    reply_to_uuid: str,
    eaccount: str,
    subject: str,
    body: dict[str, Any],
    *,
    cc_address_email_list: str | None = None,
    bcc_address_email_list: str | None = None,
    assigned_to: str | None = None,
    reminder_ts: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Send a reply to an existing Unibox email thread."""
    payload = build_payload(
        extra=extra,
        reply_to_uuid=reply_to_uuid,
        eaccount=eaccount,
        subject=subject,
        body=body,
        cc_address_email_list=cc_address_email_list,
        bcc_address_email_list=bcc_address_email_list,
        assigned_to=assigned_to,
        reminder_ts=reminder_ts,
    )
    return get_client(client).post("/emails/reply", json=payload)
