from datetime import date

import pytest
from books import sheet, xlsx
from listings import LISTINGS

import mflib
from mflib.amcs._listing import month_in
from mflib.amcs.base import Month

BOOK = "https://www.sbimf.com/docs/all-schemes.xlsx"
ROWS = f"""
<tr><td><a href="{BOOK}?a=1&amp;b=2" target="_blank">All Schemes Monthly Portfolio - as on
30th November 2026</a></td></tr>
<tr><td><a href="https://www.sbimf.com/docs/one.xlsx">SBI One Fund - NOVEMBER 2026</a></td></tr>"""


class FakeHttp:
    """Stands in for HttpClient: a search answer and a file."""

    def __init__(self, listing="", content=b""):
        self.listing, self.content, self.asked = listing, content, []

    def post_json(self, url, body):
        self.asked.append(body)
        return type("R", (), {"text": self.listing})

    def get(self, url):
        self.asked.append(url)
        return type("R", (), {"text": self.listing, "content": self.content})


AUTOMATIC = [a.code for a in mflib.list_amcs() if a.automatic]


@pytest.mark.parametrize("code", AUTOMATIC)
def test_only_the_months_own_files_are_downloaded(code):
    listing, expected = LISTINGS[code]
    http = FakeHttp(listing, xlsx(sheet()))
    assert len(mflib.get_portfolios(code, "2026-11", http=http)) == len(expected)
    assert http.asked[-len(expected) :] == expected


@pytest.mark.parametrize("code", [c for c in AUTOMATIC if c != "SBI"])
def test_a_month_missing_from_the_list(code):
    with pytest.raises(mflib.PortfolioNotFoundError):
        mflib.get_portfolios(code, "2009-01", http=FakeHttp(LISTINGS[code][0]))


@pytest.mark.parametrize("code", AUTOMATIC)
def test_an_answer_in_another_form_means_the_site_changed(code):
    with pytest.raises(mflib.SourceChangedError):
        mflib.get_portfolios(code, "2026-11", http=FakeHttp("<div>A new site</div>"))


@pytest.mark.parametrize(
    ("label", "expected"),
    [("as on 30th November 2026", "2026-11"), ("November 2026", "2026-11"),
     ("Report_Sept_30_2021.xls", "2021-09"), ("scheme details aug 2025", "2025-08"),
     ("Dismay 2026", "None"), ("Risk-o-meter", "None")],
)  # fmt: skip
def test_months_in_labels(label, expected):
    assert str(month_in(label)) == expected


def test_sbi_from_search_to_holdings():
    http = FakeHttp(ROWS, xlsx(sheet("SBI A Fund"), sheet("SBI B Fund")))
    portfolios = mflib.get_portfolios("sbi", "2026-11", http=http)
    assert [p.scheme for p in portfolios] == ["SBI A Fund", "SBI B Fund"]
    assert http.asked[0]["PSMonth"] == "November"
    assert http.asked[1] == f"{BOOK}?a=1&b=2"


def test_sbi_also_titles_it_all_scheme():
    listing = ROWS.replace("All Schemes Monthly", "All Scheme Monthly")
    assert mflib.get_portfolios("SBI", "2026-11", http=FakeHttp(listing, xlsx(sheet())))


def test_a_month_that_is_not_published():
    with pytest.raises(mflib.PortfolioNotFoundError, match=r"\[SBI\] No monthly portfolio"):
        mflib.get_portfolios("SBI", "2009-01", http=FakeHttp("<td>No Records Found</td>"))


def test_a_changed_site_is_not_mistaken_for_a_missing_month():
    with pytest.raises(mflib.SourceChangedError):
        mflib.get_portfolios("SBI", "2026-11", http=FakeHttp("<div>New site</div>"))


def test_a_file_for_the_wrong_month_is_refused():
    http = FakeHttp(ROWS, xlsx(sheet(day="October 31, 2026")))
    with pytest.raises(mflib.SourceChangedError, match="dated 2026-10-31"):
        mflib.get_portfolios("SBI", "2026-11", http=http)


def test_reading_errors_name_the_fund_house():
    with pytest.raises(mflib.ParseError, match=r"^\[SBI\] all-schemes.xlsx is a web page"):
        mflib.get_portfolios("SBI", "2026-11", http=FakeHttp(ROWS, b"<html>"))


@pytest.mark.parametrize("amc", mflib.list_amcs(), ids=lambda a: a.code)
def test_every_fund_house_keeps_the_same_contract(amc):
    assert type(amc).portfolios is mflib.Amc.portfolios  # shared, so the output is the same
    assert amc.code == amc.code.upper()
    assert amc.name.endswith("Mutual Fund")
    assert amc.page.startswith("https://")


@pytest.mark.parametrize(
    "amc", [a for a in mflib.list_amcs() if not a.automatic], ids=lambda a: a.code
)
def test_a_manual_fund_house_says_where_to_go(amc):
    with pytest.raises(mflib.ManualDownloadError) as caught:
        mflib.get_portfolios(amc.code, "2026-11", http=FakeHttp())
    assert amc.page in str(caught.value)
    assert "read_file" in str(caught.value)


def test_an_unknown_code_lists_the_known_ones():
    with pytest.raises(mflib.UnknownFundHouseError, match=r"Known codes: .*SBI"):
        mflib.get_amc("XYZ")


@pytest.mark.parametrize("bad", ["Nov 2026", "2026-13", "2026-1", "", "2999-01"])
def test_a_month_must_be_clear_and_over(bad):
    with pytest.raises(mflib.InvalidInputError):
        Month.parse(bad)


def test_months():
    assert Month.parse(date(2026, 11, 5)) == Month.parse("2026-11")
    assert Month(2025, 12).last_day == date(2025, 12, 31)
    assert Month(2024, 2).last_day == date(2024, 2, 29)


@pytest.mark.parametrize(
    ("months", "expected"),
    [(3, "2026-08"), (6, "2026-05"), (10, "2026-01"), (11, "2025-12"), (12, "2025-11")],
)
def test_going_back_some_months(months, expected):
    assert str(Month(2026, 11).earlier(months)) == expected


def test_get_changes_downloads_the_earlier_month_first(monkeypatch):
    asked = []

    def portfolios(self, month, http):
        asked.append(str(month))
        held = mflib.Holding("INE040A01034", "HDFC Bank", quantity=100.0 * month.month)
        return [mflib.Portfolio("A Fund", month.last_day, (held,))]

    monkeypatch.setattr(mflib.Amc, "portfolios", portfolios)
    changes = mflib.get_changes("SBI", "2026-11", months=6)
    assert asked == ["2026-05", "2026-11"]
    assert changes.table["quantity_change"].tolist() == [600.0]
    with pytest.raises(mflib.InvalidInputError, match="1 or more"):
        mflib.get_changes("SBI", "2026-11", months=0)
