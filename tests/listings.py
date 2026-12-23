"""What each site's file list looks like, cut down, with files that must not be picked.

``LISTINGS`` maps a fund house's code to (the site's answer, the addresses for November 2026).
"""

import json

LISTINGS: dict[str, tuple[str, list[str]]] = {}

LISTINGS["SBI"] = (
    """<a href="https://www.sbimf.com/docs/one.xlsx">SBI One Fund - NOVEMBER 2026</a>
    <a href="https://www.sbimf.com/docs/oct.xlsx">All Schemes Monthly Portfolio - 31st Oct 2026</a>
    <a href="https://www.sbimf.com/docs/nov.xlsx?a=1&amp;b=2" target="_blank">All Schemes Monthly
    Portfolio - as on 30th November 2026</a>""",
    ["https://www.sbimf.com/docs/nov.xlsx?a=1&b=2"],
)

LISTINGS["DSP"] = (
    """<a href="https://x.test/debt-30-nov-2026.xlsx">Fortnightly Portfolios as on November 30, 2026</a>
    <a href="https://x.test/nov.zip"> Portfolio Details as on November 30, 2026</a>
    <a href="https://x.test/oct.zip">Portfolio Details as on October 31, 2026</a>""",
    ["https://x.test/nov.zip"],
)

LISTINGS["FRANKLIN"] = (
    json.dumps(
        {
            "FirstDropDown": [
                {
                    "id": "MONTHLY-PORTFOLIO-DSCLR",
                    "dataRecords": {
                        "linkdata": [
                            {
                                "id": "MONTHLY-PORTFOLIO-DSCLR",
                                "dctermsTitle": "ISIN as on 30 November 2026",
                                "literatureHref": "/en-in/nov.xls",
                            },
                            {
                                "id": "MONTHLY-PORTFOLIO-DSCLR",
                                "dctermsTitle": "ISIN as on 30 October 2026",
                                "literatureHref": "/en-in/oct.xls",
                            },
                            {
                                "id": "FORTNIGHT-PORTFOLIO-DEBT-SCHEMES",
                                "literatureHref": "/en-in/debt.xls",
                                "dctermsTitle": "Fortnightly ISIN Report as on 30 November 2026",
                            },
                        ]
                    },
                }
            ]
        }
    ),
    ["https://www.franklintempletonindia.com/download/en-in/nov.xls"],
)

LISTINGS["MIRAE"] = (
    json.dumps(
        {
            "Data": [
                {
                    "Title": f"Portfolio Details as on {day} 2026 for Mirae Asset {name}",
                    "URL": f"/docs/{file}.xlsx",
                    "PublishDate": "/Date(1796860800000)/",
                }
                for day, name, file in (
                    ("30th November", "A Fund", "a_nov"),
                    ("30th November", "B Fund", "b_nov"),
                    ("31st October", "A Fund", "a_oct"),
                )
            ]
        }
    ),
    [
        "https://www.miraeassetmf.co.in/docs/a_nov.xlsx",
        "https://www.miraeassetmf.co.in/docs/b_nov.xlsx",
    ],
)

LISTINGS["MOTILAL"] = (
    json.dumps(
        {
            "results": [
                {
                    "title": "fortnightly portfolio report 30th nov 2026",
                    "path": "/dam/fortnight.xlsx",
                },
                {"title": "  scheme portfolio details - november 2026", "path": "/dam/nov.xlsx"},
                {"title": "scheme portfolio details november 2026", "path": "/dam/older-copy.xlsx"},
                {"title": "month end portfolio - november 2024", "path": "/dam/2024.xls"},
            ]
        }
    ),
    ["https://www.motilaloswalmf.com/dam/nov.xlsx"],
)

LISTINGS["PPFAS"] = (
    """<a href="/d/2026/PPFAS_Monthly_Portfolio_Report_November_30_2026.xls?0912"
    class="btn" download>Consolidated <i class="fa"> </i></a>
    <a href="/d/2026/PPLF_PPFAS_Monthly_Portfolio_Report_November_30_2026.xlsx">PPLF</a>
    <a href="/d/2026/PPFAS_Monthly_Portfolio_Report_October_31_2026.xls">Consolidated</a>""",
    ["https://amc.ppfas.com/d/2026/PPFAS_Monthly_Portfolio_Report_November_30_2026.xls?0912"],
)

LISTINGS["QUANT"] = (
    json.dumps(
        {
            "d": "<ul><li><a href='/Admin/Nov_30112026.xlsx' target='_blank'>November 2026</a></li>"
            "<li><a href='/Admin/30102026.xlsx'>October 2026</a></li></ul>"
        }
    ),
    ["https://quantmutual.com/Admin/Nov_30112026.xlsx"],
)

LISTINGS["UTI"] = (
    json.dumps(
        {"rows": [{"name": "Consolidated Portfolio November 2026", "url": "https://x.test/n.zip"}]}
    ),
    ["https://x.test/n.zip"],
)
