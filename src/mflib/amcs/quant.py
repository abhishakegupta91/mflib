"""quant Mutual Fund: one workbook a month with a sheet per scheme."""

from __future__ import annotations

from urllib.parse import urljoin

from mflib._http import HttpClient
from mflib.amcs._listing import json_field, links, month_in
from mflib.amcs.base import Amc, Month
from mflib.exceptions import SourceChangedError

_SITE = "https://quantmutual.com"
_SEARCH = f"{_SITE}/statutorydisclosures.aspx/displaydisclouser"  # spelt this way by the site


class Quant(Amc):
    """quant Mutual Fund."""

    code = "QUANT"
    name = "quant Mutual Fund"
    page = "https://quantmutual.com/statutory-disclosures"

    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Return the month's workbook.

        For a year it does not know, the site answers with another year's list, so the month is
        always checked against the label.
        """
        request = {"id": str(month.year), "cat": "Monthly Portfolio"}
        files = links(str(json_field(http.post_json(_SEARCH, request), "d", self.page)))
        if not files:
            raise SourceChangedError("The site lists no monthly portfolios.", url=self.page)
        return [urljoin(_SITE, href) for label, href in files if month_in(label) == month][:1]
