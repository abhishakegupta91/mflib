"""DSP Mutual Fund: a ZIP a month with an equity and a debt workbook."""

from __future__ import annotations

from mflib._http import HttpClient
from mflib.amcs._listing import links, month_in
from mflib.amcs.base import Amc, Month
from mflib.exceptions import SourceChangedError


class Dsp(Amc):
    """DSP Mutual Fund."""

    code = "DSP"
    name = "DSP Mutual Fund"
    page = "https://www.dspim.com/mandatory-disclosures/portfolio-disclosures"

    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Return the month's "Portfolio Details" file, not the fortnightly debt one."""
        files = [
            (label, href)
            for label, href in links(http.get(self.page).text)
            if label.lower().startswith("portfolio details as on")
        ]
        if not files:
            raise SourceChangedError("The page lists no monthly portfolios.", url=self.page)
        return [href for label, href in files if month_in(label) == month][:1]
