from __future__ import annotations

import time

import requests

from ..config import USER_AGENT

_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT


def request_json(method: str, url: str, *, attempts: int = 3, timeout: float = 30, **kwargs):
    for attempt in range(attempts):
        try:
            reply = _session.request(method, url, timeout=timeout, **kwargs)
            if reply.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"{url} answered {reply.status_code}")
            reply.raise_for_status()
            return reply.json()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as error:
            permanent = getattr(error, "response", None) is not None
            if permanent or attempt == attempts - 1:
                raise
            time.sleep(2 * 2**attempt)
