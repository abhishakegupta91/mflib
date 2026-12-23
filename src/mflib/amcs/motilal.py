"""Motilal Oswal Mutual Fund: one workbook a month with a sheet per scheme."""

from __future__ import annotations

import re
from urllib.parse import urljoin

from mflib._http import HttpClient
from mflib.amcs._listing import json_field, month_in
from mflib.amcs.base import Amc, Month

_SITE = "https://www.motilaloswalmf.com"
_SEARCH = (
    f"{_SITE}/content/aem-cloud-dept-backend-motilal-oswal/api/search-documents.json"
    "?year=&category=month%20end%20portfolio&month=&type=mf"
)
# "Scheme Portfolio Details" since 2025, "Month End Portfolio" before.
_TITLE = re.compile(r"scheme portfolio detail|month[ -]?end portfolio", re.I)


class Motilal(Amc):
    """Motilal Oswal Mutual Fund."""

    code = "MOTILAL"
    name = "Motilal Oswal Mutual Fund"
    page = "https://www.motilaloswalmf.com/downloads/scheme-portfolio-details"

    def find_files(self, month: Month, http: HttpClient) -> list[str]:
        """Return the month's workbook of all schemes, the newest if there are two.

        The list also holds fortnightly, half-yearly and performance files.
        """
        files = json_field(http.get(_SEARCH), "results", self.page)
        return [
            urljoin(_SITE, str(f["path"]))
            for f in files
            if _TITLE.search(str(f["title"])) and month_in(str(f["title"])) == month
        ][:1]
