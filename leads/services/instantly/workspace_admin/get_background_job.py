"""Instantly API v2: Get Background Job (``GET /api/v2/background-jobs/{id}``)."""

from __future__ import annotations

from typing import Any

from ..client import InstantlyClient, encode_path_segment, get_client


def get_background_job(
    job_id: str,
    *,
    client: InstantlyClient | None = None,
) -> dict[str, Any]:
    """Retrieve status and progress for an asynchronous background job."""
    return get_client(client).get(f"/background-jobs/{encode_path_segment(job_id)}")
