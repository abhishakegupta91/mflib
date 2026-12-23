"""The main calls: a fund house's holdings for a month, and what changed since."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date

from mflib._http import HttpClient
from mflib.amcs import get_amc
from mflib.amcs.base import Month
from mflib.compare import Comparison, compare
from mflib.exceptions import InvalidInputError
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


def get_changes(
    amc: str,
    month: str | date,
    *,
    months: int = 3,
    factors: Mapping[str, float] | None = None,
    renamed: Mapping[str, str] | None = None,
    http: HttpClient | None = None,
) -> Comparison:
    """Download two month-ends of a fund house and compare the shares its schemes held.

    Both months are downloaded on every call. To try several ``factors``, download once with
    :func:`get_portfolios` and call :func:`mflib.compare`.

    Args:
        amc: The fund house's code, such as "SBI".
        month: The later month: "2026-11", or any date in it.
        months: How many months to look back.
        factors: Splits and bonuses, as in :func:`mflib.compare`.
        renamed: Schemes you know were renamed, as in :func:`mflib.compare`.
        http: A client with your own timeout, pause or session.

    Returns:
        What each scheme bought and sold, and what could not be compared.

    Raises:
        InvalidInputError: An argument is not usable.
        MflibError: Either month could not be downloaded, as in :func:`get_portfolios`.

    Example:
        >>> changes = mflib.get_changes("SBI", "2026-11", months=6)  # doctest: +SKIP
    """
    if months < 1:
        raise InvalidInputError("`months` must be 1 or more.")
    house, wanted, client = get_amc(amc), Month.parse(month), http or HttpClient()
    before = house.portfolios(wanted.earlier(months), client)
    return compare(before, house.portfolios(wanted, client), factors=factors, renamed=renamed)
