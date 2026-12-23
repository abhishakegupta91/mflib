"""What each site's file list looks like, cut down, with files that must not be picked.

``LISTINGS`` maps a fund house's code to (the site's answer, the addresses for November 2026).
"""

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
