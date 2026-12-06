"""Instantly API v2: Create Account (``POST /api/v2/accounts``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def create_account(
    email: str,
    first_name: str,
    last_name: str,
    provider_code: int,
    imap_username: str,
    imap_password: str,
    imap_host: str,
    imap_port: int,
    smtp_username: str,
    smtp_password: str,
    smtp_host: str,
    smtp_port: int,
    *,
    daily_limit: int | None = None,
    sending_gap: int | None = None,
    warmup: dict[str, Any] | None = None,
    tracking_domain_name: str | None = None,
    tracking_domain_status: str | None = None,
    enable_slow_ramp: bool | None = None,
    inbox_placement_test_limit: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Connect/create a sending email account in Instantly."""
    payload = build_payload(
        extra=extra,
        email=email,
        first_name=first_name,
        last_name=last_name,
        provider_code=provider_code,
        imap_username=imap_username,
        imap_password=imap_password,
        imap_host=imap_host,
        imap_port=imap_port,
        smtp_username=smtp_username,
        smtp_password=smtp_password,
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        daily_limit=daily_limit,
        sending_gap=sending_gap,
        warmup=warmup,
        tracking_domain_name=tracking_domain_name,
        tracking_domain_status=tracking_domain_status,
        enable_slow_ramp=enable_slow_ramp,
        inbox_placement_test_limit=inbox_placement_test_limit,
    )
    return get_client(client).post("/accounts", json=payload)
