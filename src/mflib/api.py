"""The main call: a fund house's holdings for a month."""

from __future__ import annotations

from datetime import date

from mflib._http import HttpClient
from mflib.amcs import get_amc
from mflib.amcs.base import Month
from mflib.models import Portfolio


def get_portfolios(
    amc: str, month: str | date, *, http: HttpClient | None = None
) -> list[Portfolio]:
    """Download every scheme's month-end portfolio of one fund house.

    Args:
        amc: The fund house's code, such as "SBI". See :func:`mflib.list_amcs`.
        month: A month that has ended: "2026-11", or any date in it.
        http: A client with your own timeout, pause or session.

    Returns:
        One portfolio per scheme, in the file's order.

    Raises:
        InvalidInputError: The month or the code is not usable.
        ManualDownloadError: The site refuses automated requests; the message says where to
            download the file for :func:`mflib.read_file`.
        PortfolioNotFoundError: Nothing is published for that month.
        FetchError: The site could not be reached, or refused.
        SourceChangedError: The site no longer works the way mflib expects.
        ParseError: The file could not be read as a portfolio.

    Example:
        >>> portfolios = mflib.get_portfolios("SBI", "2026-11")  # doctest: +SKIP
        >>> mflib.to_frame(portfolios)  # doctest: +SKIP
    """
    house, wanted = get_amc(amc), Month.parse(month)
    return house.portfolios(wanted, http or HttpClient())
