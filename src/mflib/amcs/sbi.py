"""SBI Mutual Fund: one workbook a month with a sheet per scheme."""

from __future__ import annotations

import re

from mflib._http import HttpClient
from mflib.amcs._listing import links, month_in
from mflib.amcs.base import Amc, Month
from mflib.exceptions import SourceChangedError

_SEARCH = "https://www.sbimf.com/ajaxcall/CMS/GetSchemePortfolioSheets"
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
        for label, href in links(answer):
            if _ALL_SCHEMES.match(label) and month_in(label) == month:
                return [href]
        if "no records found" in answer.lower():
            return []
        raise SourceChangedError(
            f"The search for {month} listed no all-schemes workbook.", url=self.page
        )
