"""Core HTTP client for the Instantly.ai API v2.

Base URL: ``https://api.instantly.ai/api/v2``
Auth: Scoped Bearer token via ``INSTANTLY_API_KEY`` environment variable or Django setting.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any
from urllib.parse import quote

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

INSTANTLY_BASE_URL = "https://api.instantly.ai/api/v2"
DEFAULT_TIMEOUT = 25
DEFAULT_MAX_RETRIES = 3


class InstantlyAPIError(Exception):
    """Raised when the Instantly API returns a non-2xx response or fails after retries."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        payload: Any = None,
        response_text: str = "",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.payload = payload
        self.response_text = (response_text or "")[:4000]


class InstantlyConfigError(InstantlyAPIError):
    """Raised when INSTANTLY_API_KEY is missing or unconfigured."""


def encode_path_segment(value: str) -> str:
    """Safely URL-encode a path parameter such as an ID or email address."""
    return quote(str(value).strip(), safe="")


def clean_dict(data: dict[str, Any], extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a copy of ``data`` with ``None`` values removed and ``extra`` merged."""
    cleaned = {k: v for k, v in data.items() if v is not None}
    if extra:
        for k, v in extra.items():
            if v is not None:
                cleaned[k] = v
    return cleaned


def build_payload(extra: dict[str, Any] | None = None, **fields: Any) -> dict[str, Any]:
    """Build a request body or query parameter dict dropping ``None`` values."""
    return clean_dict(fields, extra=extra)


class InstantlyClient:
    """Reusable, retry-capable REST client for Instantly.ai API v2."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        workspace_id: str | None = None,
        base_url: str = INSTANTLY_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> None:
        self.api_key = (
            api_key
            or os.getenv("INSTANTLY_API_KEY")
            or getattr(settings, "INSTANTLY_API_KEY", None)
        )
        self.workspace_id = workspace_id or os.getenv("INSTANTLY_WORKSPACE_ID") or None
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max(1, max_retries)

    def __repr__(self) -> str:
        return (
            f"InstantlyClient(base_url={self.base_url!r}, "
            f"api_key={'***' if self.api_key else None!r})"
        )

    def _headers(self, *, include_content_type: bool = True) -> dict[str, str]:
        if not self.api_key:
            raise InstantlyConfigError(
                "INSTANTLY_API_KEY is not configured. Add it to your environment or .env file."
            )
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        if include_content_type:
            headers["Content-Type"] = "application/json"
        if self.workspace_id:
            headers["x-as-workspace"] = self.workspace_id
        return headers

    def _retry_delay(self, response: requests.Response | None, attempt: int) -> float:
        if response is not None:
            retry_after = response.headers.get("Retry-After")
            if retry_after:
                try:
                    return max(0.5, min(float(retry_after), 30.0))
                except ValueError:
                    pass
        return float(2 ** attempt)

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        expect_json: bool = True,
    ) -> Any:
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers = self._headers(include_content_type=json is not None)
        clean_params = clean_dict(params) if params else None

        last_exc: Exception | None = None
        last_response: requests.Response | None = None

        for attempt in range(1, self.max_retries + 1):
            response: requests.Response | None = None
            try:
                response = requests.request(
                    method=method.upper(),
                    url=url,
                    params=clean_params,
                    json=json,
                    headers=headers,
                    timeout=self.timeout,
                )
                if response.status_code == 429 or response.status_code >= 500:
                    last_response = response
                    logger.warning(
                        "Instantly %s %s transient HTTP %d (attempt %d/%d): %s",
                        method, path, response.status_code, attempt, self.max_retries, response.text[:300],
                    )
                    if attempt < self.max_retries:
                        time.sleep(self._retry_delay(response, attempt))
                    continue

                return self._parse_response(response, expect_json=expect_json)
            except requests.RequestException as exc:
                last_exc = exc
                logger.warning(
                    "Instantly %s %s network error (attempt %d/%d): %s",
                    method, path, attempt, self.max_retries, exc,
                )
                if attempt < self.max_retries:
                    time.sleep(self._retry_delay(None, attempt))
            finally:
                if response is not None:
                    response.close()

        if last_response is not None:
            return self._parse_response(last_response, expect_json=expect_json)

        raise InstantlyAPIError(
            f"Instantly API request failed after {self.max_retries} attempts: {last_exc}",
        )

    def _parse_response(self, response: requests.Response, *, expect_json: bool = True) -> Any:
        text = response.text or ""
        parsed: Any = None
        if text:
            try:
                parsed = response.json()
            except ValueError:
                parsed = None

        if not (200 <= response.status_code < 300):
            detail = ""
            if isinstance(parsed, dict):
                detail = str(
                    parsed.get("message")
                    or parsed.get("error")
                    or parsed.get("detail")
                    or parsed
                )
            else:
                detail = text[:400]
            raise InstantlyAPIError(
                f"Instantly API HTTP {response.status_code}: {detail or response.reason}",
                status_code=response.status_code,
                payload=parsed,
                response_text=text,
            )

        if not expect_json:
            return text
        if parsed is not None:
            return parsed
        return {"ok": True, "raw": text} if text else {"ok": True}

    def get(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        return self.request("GET", path, params=params)

    def get_text(self, path: str, *, params: dict[str, Any] | None = None) -> str:
        return self.request("GET", path, params=params, expect_json=False)

    def post(
        self,
        path: str,
        *,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return self.request("POST", path, params=params, json=json)

    def patch(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return self.request("PATCH", path, params=params, json=json)

    def delete(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return self.request("DELETE", path, params=params, json=json)


def get_client(
    client: InstantlyClient | None = None,
    *,
    api_key: str | None = None,
    workspace_id: str | None = None,
) -> InstantlyClient:
    """Return the passed client or construct one from environment/settings."""
    if client is not None:
        return client
    return InstantlyClient(api_key=api_key, workspace_id=workspace_id)
