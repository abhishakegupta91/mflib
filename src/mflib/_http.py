"""The one place mflib talks to a website: honest, slow, and clear about failures."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

import requests

from mflib._version import __version__
from mflib.exceptions import AccessDeniedError, FetchError, NetworkError

logger = logging.getLogger(__name__)

# Says what we are. mflib never pretends to be a browser: a site that refuses this is respected.
USER_AGENT = f"mflib/{__version__} (python-requests)"
_REFUSED = {401, 403, 406}
_TOO_MANY = 429
_LONGEST_WAIT = 60.0  # seconds; a site asking for more gets an error, not a silent hang
# A download that breaks off half-way arrives as one of the last two.
_PASSING = (
    requests.ConnectionError,
    requests.Timeout,
    requests.exceptions.ChunkedEncodingError,
    requests.exceptions.ContentDecodingError,
)


class HttpClient:
    """A small wrapper over a requests session.

    Only faults that may pass are tried again: no answer, a download that broke off, a server
    error (5xx) and "too many requests" (429). It waits 2, then 4 seconds, or as long as the site
    asks in ``Retry-After``, up to a minute. A refusal, a missing page and a bad certificate are
    never retried. Trying again is safe, since mflib only ever reads.

    Args:
        timeout: Seconds to wait for a connection, and for each part of an answer.
        attempts: How often to try in all, the first time included.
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
            NetworkError: A passing fault on every attempt, or a site asking for a long wait.
            FetchError: Any other status that is not a success.
        """
        return self._send("GET", url, None)

    def post_json(self, url: str, body: Mapping[str, object]) -> requests.Response:
        """Send a JSON body to a search address. Raises the same errors as :meth:`get`."""
        return self._send("POST", url, body)

    def _send(self, method: str, url: str, body: Mapping[str, object] | None) -> requests.Response:
        attempt = 1
        while True:
            self._wait_turn(url)
            status: int | None = None
            wait = 2.0**attempt
            try:
                response = self._session.request(method, url, json=body, timeout=self._timeout)
            except requests.exceptions.SSLError as error:
                raise FetchError(f"The site's certificate failed: {error}", url=url) from error
            except _PASSING as error:
                problem = f"The connection failed: {type(error).__name__}."
            except requests.RequestException as error:
                raise FetchError(f"The request failed: {error}", url=url) from error
            else:
                status = response.status_code
                if status != _TOO_MANY and status < 500:
                    return _checked(response, url)
                problem = f"The site answered with HTTP {status}."
                wait = _retry_after(response) or wait
            logger.warning(
                "%s %s, attempt %s of %s: %s", method, url, attempt, self._attempts, problem
            )
            if attempt >= self._attempts or wait > _LONGEST_WAIT:
                hint = f"Try again in {wait:.0f} seconds." if wait > _LONGEST_WAIT else None
                raise NetworkError(
                    f"{problem} Tried {attempt} time{'s' if attempt > 1 else ''}.",
                    url=url,
                    status_code=status,
                    hint=hint or "Try again later.",
                )
            self._sleep(wait)
            attempt += 1

    def _wait_turn(self, url: str) -> None:
        host = urlsplit(url).netloc
        if host in self._last:
            wait = self._last[host] + self._pause - time.monotonic()
            if wait > 0:
                self._sleep(wait)
        self._last[host] = time.monotonic()


def _retry_after(response: requests.Response) -> float | None:
    """Return the seconds a site asks us to wait, given as a number or a date."""
    value = response.headers.get("Retry-After", "").strip()
    if value.isdigit():
        return float(value)
    try:
        when = parsedate_to_datetime(value)
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())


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
