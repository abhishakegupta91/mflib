"""PPFAS Mutual Fund (Parag Parikh): one consolidated workbook a month."""

from __future__ import annotations

from urllib.parse import urljoin

from mflib._http import HttpClient
from mflib.amcs._listing import links, month_in
from mflib.amcs.base import Amc, Month
from mflib.exceptions import SourceChangedError


class Ppfas(Amc):
    """PPFAS Mutual Fund."""

    code = "PPFAS"
    name = "PPFAS Mutual Fund"
    page = "https://amc.ppfas.com/downloads/portfolio-disclosure/"

    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Return the month's "Consolidated" workbook; its month is only in the file name."""
        files = [
            href
            for label, href in links(http.get(self.page).text)
            if label.lower().startswith("consolidated")
        ]
        if not files:
            raise SourceChangedError("The page lists no consolidated portfolios.", url=self.page)
        return [
            urljoin(self.page, href) for href in files if month_in(href.rsplit("/", 1)[-1]) == month
        ][:1]
