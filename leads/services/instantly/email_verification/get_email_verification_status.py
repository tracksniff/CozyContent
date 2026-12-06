"""Instantly API v2: Get Email Verification Status (``GET /api/v2/email-verification/{email}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_email_verification_status(
    email: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Check the verification status of an email address."""
    return get_client(client).get(
        f"/email-verification/{encode_path_segment(email)}"
    )
