"""The one place mflib talks to a website: honest, slow, and clear about failures."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping
from urllib.parse import urlsplit

import requests

from mflib._version import __version__
from mflib.exceptions import AccessDeniedError, FetchError, NetworkError

logger = logging.getLogger(__name__)

# Says what we are. mflib never pretends to be a browser: a site that refuses this is respected.
USER_AGENT = f"mflib/{__version__} (python-requests)"
_REFUSED = {401, 403, 406, 429}


class HttpClient:
    """A small wrapper over a requests session.

    Args:
        timeout: Seconds to wait for a connection, and for each part of an answer.
        attempts: How often to try when the connection or the server fails.
        pause: Least seconds between two requests to the same host.
        session: A session to use, for a proxy or custom certificates.
        sleep: Replaces ``time.sleep`` in tests.
    """

    def __init__(
        self,
        *,
        timeout: float = 60,
        attempts: int = 3,
        pause: float = 1.0,
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._session = session or requests.Session()
        self._session.headers["User-Agent"] = USER_AGENT
        self._timeout = timeout
        self._attempts = max(1, attempts)
        self._pause = pause
        self._sleep = sleep
        self._last: dict[str, float] = {}

    def get(self, url: str) -> requests.Response:
        """Fetch an address.

        Raises:
            AccessDeniedError: The site refuses automated requests.
            NetworkError: No answer, or a server error, on every attempt.
            FetchError: Any other status that is not a success.
        """
        return self._send("GET", url, None)

    def post_json(self, url: str, body: Mapping[str, object]) -> requests.Response:
        """Send a JSON body to a search address. Raises the same errors as :meth:`get`."""
        return self._send("POST", url, body)

    def _send(self, method: str, url: str, body: Mapping[str, object] | None) -> requests.Response:
        problem = ""
        status: int | None = None
        for attempt in range(1, self._attempts + 1):
            if attempt > 1:
                self._sleep(2.0 ** (attempt - 1))
            self._wait_turn(url)
            try:
                response = self._session.request(method, url, json=body, timeout=self._timeout)
            except (requests.ConnectionError, requests.Timeout) as error:
                problem, status = f"No answer: {type(error).__name__}.", None
            except requests.RequestException as error:
                raise FetchError(f"The request failed: {error}", url=url) from error
            else:
                if response.status_code < 500:
                    return _checked(response, url)
                status = response.status_code
                problem = f"The site answered with server error {status}."
            logger.warning(
                "%s %s, attempt %s of %s: %s", method, url, attempt, self._attempts, problem
            )
        raise NetworkError(problem, url=url, status_code=status, hint="Try again later.")

    def _wait_turn(self, url: str) -> None:
        host = urlsplit(url).netloc
        if host in self._last:
            wait = self._last[host] + self._pause - time.monotonic()
            if wait > 0:
                self._sleep(wait)
        self._last[host] = time.monotonic()


def _checked(response: requests.Response, url: str) -> requests.Response:
    status = response.status_code
    if status in _REFUSED:
        raise AccessDeniedError(
            f"The site refused the request (HTTP {status}).",
            url=url,
            status_code=status,
            hint="Download the file in a browser and pass it to mflib.read_file().",
        )
    if not response.ok:
        raise FetchError(f"The site answered with HTTP {status}.", url=url, status_code=status)
    return response
