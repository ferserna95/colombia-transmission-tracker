"""HTTP access with bounded retries."""

from __future__ import annotations

import time

import httpx

RETRY_STATUS = {429, 500, 502, 503, 504}
USER_AGENT = "colombia-transmission-tracker/0.1"


class SourceError(RuntimeError):
    """A source is unreachable or no longer looks the way we expect."""


def make_client() -> httpx.Client:
    return httpx.Client(
        timeout=httpx.Timeout(60, connect=20),
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )


def request(
    client: httpx.Client,
    method: str,
    url: str,
    *,
    params: dict[str, str] | None = None,
    attempts: int = 4,
) -> httpx.Response:
    problem = ""
    for attempt in range(attempts):
        if attempt:
            time.sleep(2.0**attempt)
        try:
            response = client.request(method, url, params=params)
        except httpx.TransportError as exc:
            problem = f"{type(exc).__name__}: {exc}"
            continue
        if response.is_success:
            return response
        problem = f"HTTP {response.status_code}"
        if response.status_code not in RETRY_STATUS:
            break
    raise SourceError(f"{method} {url} failed: {problem}")
