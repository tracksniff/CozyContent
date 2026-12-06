"""Instantly API v2: Test AI Reply Label Prediction (``POST /api/v2/lead-labels/ai-reply-label``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, build_payload, get_client


def test_ai_reply_label(
    reply_text: str,
    *,
    extra: dict[str, Any] | None = None,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Test how Instantly's AI classifies an incoming reply text against workspace labels."""
    payload = build_payload(extra=extra, reply_text=reply_text)
    return get_client(client).post("/lead-labels/ai-reply-label", json=payload)
