"""UTI Mutual Fund: a ZIP a month, whose exposure workbook holds every scheme in one sheet."""

from __future__ import annotations

from mflib._http import HttpClient
from mflib.amcs._listing import json_field, month_in
from mflib.amcs.base import Amc, Month

_SEARCH = "https://www.utimf.com/api/get-consolidate-portfolio-disclosure"


class Uti(Amc):
    """UTI Mutual Fund."""

    code = "UTI"
    name = "UTI Mutual Fund"
    page = "https://www.utimf.com/downloads/consolidate-all-portfolio-disclosure"

    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Return the month's "Consolidated Portfolio" ZIP."""
        answer = http.get(f"{_SEARCH}?year={month.year}&month={month.name}")
        rows = json_field(answer, "rows", self.page)
        return [str(r["url"]) for r in rows if month_in(str(r["name"])) == month][:1]
