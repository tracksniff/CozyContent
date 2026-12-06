"""Instantly API v2: Get ESP Options (``GET /api/v2/inbox-placement-tests/email-service-provider-options``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, get_client


def get_esp_options(
    *,
    client: InstantlyClient | None = None,
) -> Any:
    """List supported email service provider options for inbox placement tests."""
    return get_client(client).get(
        "/inbox-placement-tests/email-service-provider-options"
    )
