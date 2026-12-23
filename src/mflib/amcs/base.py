"""What every fund house (AMC) has in common.

A fund house that can be downloaded from is a subclass of :class:`Amc` with one method,
:meth:`Amc.find_files`: given a month, where are the files? Downloading, reading, checking and
error messages are shared, so all fund houses behave the same.
"""

from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta
from typing import ClassVar, final
from urllib.parse import unquote, urlsplit

from mflib._http import HttpClient
from mflib._reader import read_bytes
from mflib.exceptions import (
    InvalidInputError,
    ManualDownloadError,
    MflibError,
    PortfolioNotFoundError,
    SourceChangedError,
)
from mflib.models import Portfolio

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True, order=True)
class Month:
    """A calendar month."""

    year: int
    month: int

    @classmethod
    def parse(cls, value: str | date | Month) -> Month:
        """Accept "2026-11", any date in the month, or a Month.

        Raises:
            InvalidInputError: Not a month, or one that has not ended yet.
        """
        if isinstance(value, date):
            result = cls(value.year, value.month)
        elif isinstance(value, Month):
            result = value
        elif m := re.fullmatch(r"(\d{4})-(0[1-9]|1[0-2])", str(value).strip()):
            result = cls(int(m[1]), int(m[2]))
        else:
            raise InvalidInputError(f"{value!r} is not a month.", hint='Write it as "2026-11".')
        if result.last_day >= date.today():
            raise InvalidInputError(
                f"{result} has not ended yet.", hint="Portfolios are published after month end."
            )
        return result

    @property
    def last_day(self) -> date:
        """The last calendar day of the month."""
        following = date(self.year + self.month // 12, self.month % 12 + 1, 1)
        return following - timedelta(days=1)

    def earlier(self, months: int) -> Month:
        """Return the month a number of months before this one."""
        years, month = divmod(self.year * 12 + self.month - 1 - months, 12)
        return Month(years, month + 1)

    @property
    def name(self) -> str:
        """The month's English name, such as "November", whatever the computer's language."""
        return (
            "January", "February", "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December",
        )[self.month - 1]  # fmt: skip

    def contains(self, day: date) -> bool:
        """Tell whether a day falls in this month."""
        return (day.year, day.month) == (self.year, self.month)

    def __str__(self) -> str:
        return f"{self.year}-{self.month:02d}"


class Amc(ABC):
    """One fund house.

    Attributes:
        code: Short name used in calls, such as "SBI".
        name: Full name.
        page: The fund house's own portfolio page, for people.
        automatic: Whether mflib can download from it.
    """

    code: ClassVar[str]
    name: ClassVar[str]
    page: ClassVar[str]
    automatic: ClassVar[bool] = True

    @abstractmethod
    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Return the addresses of the month's portfolio files.

        Return an empty list when the site works but has nothing for that month, and raise
        ``SourceChangedError`` when its answer is not what this class was written for.
        """

    @final
    def portfolios(self, month: Month, http: HttpClient) -> list[Portfolio]:
        """Download and read every scheme's portfolio for a month.

        Final on purpose: a fund house only finds files, so all of them return the same thing.
        It is all or nothing: if one file fails, the error is raised and no partial list returned.

        Raises:
            PortfolioNotFoundError: Nothing is published for the month.
            SourceChangedError: The files found are for another month.
            FetchError: The site could not be reached, or refused.
            ParseError: A file could not be read.
        """
        try:
            urls = self.find_files(month, http)
            if not urls:
                raise PortfolioNotFoundError(
                    f"No monthly portfolio for {month}.",
                    url=self.page,
                    hint="Fund houses publish within about 10 days of month end.",
                )
            found: list[Portfolio] = []
            for url in urls:
                logger.info("%s %s: downloading %s", self.code, month, url)
                name = unquote(urlsplit(url).path).rsplit("/", 1)[-1]
                found += read_bytes(http.get(url).content, name)
            if wrong := sorted({p.as_of for p in found if not month.contains(p.as_of)}):
                raise SourceChangedError(
                    f"Asked for {month} but the file is dated {', '.join(map(str, wrong))}.",
                    url=urls[0],
                )
        except MflibError as error:
            error.fund_house = error.fund_house or self.code
            raise
        return found


class ManualAmc(Amc):
    """A fund house whose site refuses automated requests: people download, mflib reads."""

    automatic = False

    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Say where to download the file by hand."""
        raise ManualDownloadError(
            "This fund house cannot be downloaded from automatically.",
            url=self.page,
            hint=f"Download the {month} file in a browser and pass it to mflib.read_file().",
        )
