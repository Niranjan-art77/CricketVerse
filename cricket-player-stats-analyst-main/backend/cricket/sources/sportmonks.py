from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import time
from typing import Any

import httpx

from backend.core.config import get_settings


class SportMonksClient:
    """Optional client for the documented SportMonks Cricket API v2.0."""

    name = "sportmonks"
    documentation_url = "https://docs.sportmonks.com/v2/cricket-api"
    account_url = "https://my.sportmonks.com/register"
    coverage = "Provider plan dependent; available endpoints and competition coverage vary by subscription."

    def __init__(
        self,
        api_token: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = 30.0,
    ):
        settings = get_settings()
        configured_token = settings.sportmonks_api_token
        self._api_token = api_token or (
            configured_token.get_secret_value() if configured_token else None
        )
        self._base_url = (base_url or settings.sportmonks_base_url).rstrip("/")
        self._timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self._api_token)

    def fetch(self, resource: str, *, resource_id: int | None = None, **params: Any) -> dict:
        if not self._api_token:
            raise RuntimeError(
                "SportMonks is not configured. Set CRICKETVERSE_SPORTMONKS_API_TOKEN."
            )
        if resource not in {"fixtures", "players", "teams", "leagues", "seasons", "venues"}:
            raise ValueError(f"Unsupported SportMonks resource: {resource}")
        path = f"{resource}/{resource_id}" if resource_id is not None else resource
        url = f"{self._base_url}/{path}"
        query = dict(params)
        query["api_token"] = self._api_token
        for attempt in range(3):
            try:
                response = httpx.get(url, params=query, timeout=self._timeout)
                response.raise_for_status()
                body = response.json()
                if not isinstance(body, dict):
                    raise ValueError("SportMonks returned a non-object JSON response")
                return body
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code not in {429, 500, 502, 503, 504} or attempt == 2:
                    raise RuntimeError(
                        f"SportMonks request failed with HTTP {exc.response.status_code}"
                    ) from None
                retry_after = exc.response.headers.get("Retry-After")
                if retry_after:
                    try:
                        delay = float(retry_after)
                    except ValueError:
                        try:
                            retry_at = parsedate_to_datetime(retry_after)
                            if retry_at.tzinfo is None:
                                retry_at = retry_at.replace(tzinfo=timezone.utc)
                            delay = (retry_at - datetime.now(timezone.utc)).total_seconds()
                        except (TypeError, ValueError, OverflowError):
                            delay = 2**attempt
                    time.sleep(max(0.1, min(delay, 30)))
                    continue
                time.sleep(2**attempt)
            except (httpx.RequestError, ValueError) as exc:
                if attempt == 2:
                    raise RuntimeError(
                        f"SportMonks request failed ({type(exc).__name__})"
                    ) from None
                time.sleep(2**attempt)

        raise RuntimeError("SportMonks request failed after retry attempts")

    def fetch_fixture(self, fixture_id: int) -> dict:
        return self.fetch(
            "fixtures",
            resource_id=fixture_id,
            include="runs,batting,bowling,lineup,balls,venue",
        )
