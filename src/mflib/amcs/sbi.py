"""SBI Mutual Fund: one workbook a month with a sheet per scheme."""

from __future__ import annotations

import html
import re

from mflib._cells import find_date
from mflib._http import HttpClient
from mflib.amcs.base import Amc, Month
from mflib.exceptions import SourceChangedError

_SEARCH = "https://www.sbimf.com/ajaxcall/CMS/GetSchemePortfolioSheets"
_LINK = re.compile(r'<a\s[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
_ALL_SCHEMES = re.compile(r"all schemes? monthly", re.I)  # the site has used both


class Sbi(Amc):
    """SBI Mutual Fund."""

    code = "SBI"
    name = "SBI Mutual Fund"
    page = "https://www.sbimf.com/portfolios"

    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Return the month's "All Schemes Monthly Portfolio" workbook.

        The search answers with table rows of links, or the words "No Records Found".
        """
        answer = http.post_json(
            _SEARCH,
            {
                "FundId": "",
                "PSYear": str(month.year),
                "PSMonth": month.name,
                "PSFrequency": "Monthly",
            },
        ).text
        for href, label in _LINK.findall(answer):
            day = find_date(label)
            if _ALL_SCHEMES.match(label.strip()) and day and month.contains(day):
                return [html.unescape(href)]
        if "no records found" in answer.lower():
            return []
        raise SourceChangedError(
            f"The search for {month} listed no all-schemes workbook.", url=self.page
        )
