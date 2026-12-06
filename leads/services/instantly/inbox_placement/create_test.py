"""Instantly API v2: Create Inbox Placement Test (``POST /api/v2/inbox-placement-tests``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_inbox_placement_test(
    name: str,
    type: int,  # noqa: A002
    email_subject: str,
    email_body: str,
    recipients_labels: list[dict[str, Any]],
    *,
    sending_method: int | None = None,
    emails: list[str] | None = None,
    tags: list[str] | None = None,
    schedule: dict[str, Any] | None = None,
    automations: list[dict[str, Any]] | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Create a one-time or automated inbox placement deliverability test."""
    payload = build_payload(
        extra=extra,
        name=name,
        type=type,
        email_subject=email_subject,
        email_body=email_body,
        recipients_labels=recipients_labels,
        sending_method=sending_method,
        emails=emails,
        tags=tags,
        schedule=schedule,
        automations=automations,
    )
    return get_client(client).post("/inbox-placement-tests", json=payload)
