"""Franklin Templeton Mutual Fund: one workbook a month with a sheet per scheme."""

from __future__ import annotations

from collections.abc import Iterator

from mflib._http import HttpClient
from mflib.amcs._listing import json_field, month_in
from mflib.amcs.base import Amc, Month
from mflib.exceptions import SourceChangedError

_SITE = "https://www.franklintempletonindia.com"
_SEARCH = f"{_SITE}/api/literature/v1/responseLitJson?type=report"
_KIND = "MONTHLY-PORTFOLIO-DSCLR"


class Franklin(Amc):
    """Franklin Templeton Mutual Fund. Its portfolios are dated the last working day."""

    code = "FRANKLIN"
    name = "Franklin Templeton Mutual Fund"
    page = "https://www.franklintempletonindia.com/reports"

    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Return the month's "ISIN as on ..." workbook."""
        files = list(_monthly(json_field(http.get(_SEARCH), "FirstDropDown", self.page)))
        if not files:
            raise SourceChangedError("The site lists no monthly portfolios.", url=self.page)
        # The address without /download answers with a web page instead of the file.
        return [f"{_SITE}/download{href}" for title, href in files if month_in(title) == month][:1]


def _monthly(node: object) -> Iterator[tuple[str, str]]:
    """Yield (title, address) of the monthly portfolios, wherever they are in the menu."""
    if isinstance(node, dict):
        if node.get("id") == _KIND and node.get("literatureHref"):
            yield str(node.get("dctermsTitle")), str(node["literatureHref"])
        for child in node.values():
            yield from _monthly(child)
    elif isinstance(node, list):
        for child in node:
            yield from _monthly(child)
