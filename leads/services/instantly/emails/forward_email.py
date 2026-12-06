"""Instantly API v2: Forward Email (``POST /api/v2/emails/forward``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def forward_email(
    reply_to_uuid: str,
    eaccount: str,
    to_address_email_list: str,
    subject: str,
    body: dict[str, Any],
    *,
    cc_address_email_list: str | None = None,
    bcc_address_email_list: str | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Forward an email from the Unibox."""
    payload = build_payload(
        extra=extra,
        reply_to_uuid=reply_to_uuid,
        eaccount=eaccount,
        to_address_email_list=to_address_email_list,
        subject=subject,
        body=body,
        cc_address_email_list=cc_address_email_list,
        bcc_address_email_list=bcc_address_email_list,
    )
    return get_client(client).post("/emails/forward", json=payload)
