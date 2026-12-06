"""Instantly API v2: Update Account (``PATCH /api/v2/accounts/{email}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, encode_path_segment, get_client


def update_account(
    email: str,
    *,
    first_name: str | None = None,
    last_name: str | None = None,
    warmup: dict[str, Any] | None = None,
    daily_limit: int | None = None,
    sending_gap: int | None = None,
    tracking_domain_name: str | None = None,
    tracking_domain_status: str | None = None,
    skip_cname_check: bool | None = None,
    enable_slow_ramp: bool | None = None,
    inbox_placement_test_limit: int | None = None,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Update settings (daily limit, warmup, tracking domain, etc.) on an email account."""
    payload = build_payload(
        extra=extra,
        first_name=first_name,
        last_name=last_name,
        warmup=warmup,
        daily_limit=daily_limit,
        sending_gap=sending_gap,
        tracking_domain_name=tracking_domain_name,
        tracking_domain_status=tracking_domain_status,
        skip_cname_check=skip_cname_check,
        enable_slow_ramp=enable_slow_ramp,
        inbox_placement_test_limit=inbox_placement_test_limit,
    )
    return get_client(client).patch(
        f"/accounts/{encode_path_segment(email)}",
        json=payload,
    )
