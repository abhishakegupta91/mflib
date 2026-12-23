"""Every error mflib raises on purpose.

All of them derive from :class:`MflibError`, so one ``except`` catches the library and nothing
else. Each message says what failed, for which fund house, and what to do next.

.. code-block:: text

    MflibError
    ├── InvalidInputError (also ValueError)   the call itself is wrong
    │   └── UnknownFundHouseError
    ├── ManualDownloadError                   known fund house, but no automatic download
    ├── FetchError                            the website did not give us the file
    │   ├── NetworkError                      timeout, connection, server error: worth retrying
    │   └── AccessDeniedError                 the site refuses automated requests: do not retry
    ├── PortfolioNotFoundError                the site works, that month is not there
    ├── SourceChangedError                    the site or file changed: mflib needs an update
    └── ParseError                            the file could not be read as a portfolio
"""

from __future__ import annotations


class MflibError(Exception):
    """Base class of every mflib error.

    Attributes:
        message: What went wrong.
        fund_house: Code of the fund house concerned, if any.
        url: Address concerned, if any.
        hint: What the caller can do about it, if anything.
    """

    def __init__(
        self,
        message: str,
        *,
        fund_house: str | None = None,
        url: str | None = None,
        hint: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.fund_house = fund_house
        self.url = url
        self.hint = hint

    def __str__(self) -> str:
        text = f"[{self.fund_house}] {self.message}" if self.fund_house else self.message
        if self.url:
            text += f" ({self.url})"
        if self.hint:
            text += f" Hint: {self.hint}"
        return text


class InvalidInputError(MflibError, ValueError):
    """An argument is not usable, such as a month that has not ended."""


class UnknownFundHouseError(InvalidInputError):
    """No fund house has this code."""


class ManualDownloadError(MflibError):
    """The fund house has to be downloaded in a browser, then read with ``read_file``."""


class FetchError(MflibError):
    """The website did not give us what we asked for.

    Attributes:
        status_code: HTTP status, when there was an answer.
    """

    def __init__(
        self,
        message: str,
        *,
        fund_house: str | None = None,
        url: str | None = None,
        hint: str | None = None,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message, fund_house=fund_house, url=url, hint=hint)
        self.status_code = status_code


class NetworkError(FetchError):
    """A timeout, a failed connection or a server error: trying again later may work."""


class AccessDeniedError(FetchError):
    """The site refuses automated requests. mflib never works around that."""


class PortfolioNotFoundError(MflibError):
    """The site answered, but has no portfolio for that month."""


class SourceChangedError(MflibError):
    """The site or file no longer looks the way mflib expects; mflib needs an update."""


class ParseError(MflibError):
    """The file could not be read as a portfolio."""
