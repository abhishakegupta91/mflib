"""Mirae Asset Mutual Fund: one workbook per scheme, about 100 a month."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin

from mflib._http import HttpClient
from mflib.amcs._listing import json_field, month_in
from mflib.amcs.base import Amc, Month

_SITE = "https://www.miraeassetmf.co.in"
_SEARCH = f"{_SITE}/AjaxService/GetDownloadsData"
_PAGE_SIZE = 1000


class Mirae(Amc):
    """Mirae Asset Mutual Fund."""

    code = "MIRAE"
    name = "Mirae Asset Mutual Fund"
    page = "https://www.miraeassetmf.co.in/downloads/portfolio"

    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Return the month's workbooks, one per scheme.

        The list is newest first and covers every month, so pages are read until one reaches
        files published before the month ended.
        """
        found: list[str] = []
        page = 1
        while True:
            request = {"modulename": "portfolio_tab1", "pgno": page, "pgsize": _PAGE_SIZE}
            files = json_field(http.post_json(_SEARCH, {"request": request}), "Data", self.page)
            found += [
                urljoin(_SITE, str(f["URL"])) for f in files if month_in(str(f["Title"])) == month
            ]
            if len(files) < _PAGE_SIZE or _published_by_month_end(files[-1], month):
                return list(dict.fromkeys(found))
            page += 1


def _published_by_month_end(file: dict[str, object], month: Month) -> bool:
    """Read a date written as "/Date(1796860800000)/", milliseconds since 1970."""
    m = re.search(r"\d+", str(file["PublishDate"]))
    if not m:
        return False
    return datetime.fromtimestamp(int(m[0]) / 1000, timezone.utc).date() <= month.last_day
