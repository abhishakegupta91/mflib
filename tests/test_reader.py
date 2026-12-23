from datetime import date

import pytest
from books import HDFC, HEADER, ICICI, RIL, sheet, xlsx, zipped

from mflib._reader import read_bytes
from mflib.exceptions import ParseError

BINARY = zipped({"[Content_Types].xml": b"x", "xl/workbook.bin": b"x"})


def read(*sheets):
    return read_bytes(xlsx(*sheets), "f.xlsx")


@pytest.mark.parametrize("scale", [1.0, 0.01])
def test_a_plain_sheet_in_percent_whatever_the_file_uses(scale):
    (p,) = read(sheet(scale=scale))
    assert (p.scheme, p.as_of, p.net_assets_lakh) == ("A Flexi Cap Fund", date(2026, 11, 30), 1000)
    assert [(h.isin, h.quantity) for h in p.holdings] == [(HDFC, 1000), (ICICI, 500)]
    assert [h.weight_pct for h in p.holdings] == pytest.approx([60, 30])
    assert p.holdings[0].section == "Equity & Equity related"
    assert p.warnings == ()


@pytest.mark.parametrize(
    "name", ["A India TAXSHIELD", "A Developed Market ETFs FOFs", "A Fund - 9% Bond 23 Dec 2021"]
)
def test_a_scheme_name_without_the_usual_words(name):
    assert read(sheet(name))[0].scheme == name


def test_a_macs_hidden_files_in_a_zip_are_skipped():
    content = zipped({"a.xlsx": xlsx(sheet()), "__MACOSX/._a.xlsx": b"junk"})
    assert len(read_bytes(content, "f.zip")) == 1


def test_a_fixed_maturity_plan_has_a_name_too():
    assert read(sheet("A FMP Series - 270 - 1172 Days"))[0].scheme.startswith("A FMP")


def test_columns_are_found_by_name_not_position():
    rows = [tuple(reversed(r)) if len(r) == 6 else r for r in sheet()]
    assert [h.isin for h in read(rows)[0].holdings] == [HDFC, ICICI]


def test_a_future_printed_with_the_shares_isin_is_marked():
    future = [("DERIVATIVES",), ("(a) Index / Stock Futures",),
              ("Reliance", RIL, "Petroleum", 10, 400, 40)]  # fmt: skip
    (p,) = read(sheet(extra=future))
    assert [h.is_derivative for h in p.holdings] == [False, False, True]
    assert p.warnings == ()  # 130% in all, but only 90% held


def test_a_header_without_a_scheme_continues_the_table():
    rows = [*sheet()[:-1], HEADER, ("FUTURES",), ("Reliance", RIL, "Oil", -10, -40, -4)]
    (p,) = read(rows)
    assert (len(p.holdings), p.holdings[2].quantity) == (3, -10)


def test_several_schemes_in_one_sheet():
    one = [("SCHEME: One Fund",), *sheet()[1:-1], ("TOTAL : One Fund", None, None, None, 1000)]
    two = [("SCHEME: Two Fund",), *sheet()[1:]]
    portfolios = read(one + two)
    assert [(p.scheme, len(p.holdings), p.net_assets_lakh) for p in portfolios] == [
        ("One Fund", 2, 1000), ("Two Fund", 2, 1000)]  # fmt: skip


def test_an_old_table_below_is_left_out_and_said_so():
    (p,) = read(sheet() + sheet(day="March 06, 2020"))
    assert len(p.holdings) == 2
    assert p.warnings == ("A second table dated 2020-03-06 was left out.",)


def test_a_second_scheme_without_a_name_is_never_merged_into_the_first():
    with pytest.raises(ParseError, match="No scheme name"):
        read(sheet() + sheet(scheme=""))


def test_rows_after_the_grand_total_are_not_holdings():
    (p,) = read([*sheet(), ("Defaulted bond", RIL, None, 1, 0, 0)])
    assert len(p.holdings) == 2


def test_doubts_are_reported_with_the_data():
    bad = [("Typo Limited", "INE040A01035", "Banks", 1, 100, 50)]
    (p,) = read(sheet(extra=bad))
    assert len(p.holdings) == 3
    text = " ".join(p.warnings)
    assert "check digit is wrong: INE040A01035" in text
    assert "add up to 140.0%" in text
    assert "Weight does not match value / net assets: INE040A01035" in text


def test_a_zip_of_workbooks():
    content = zipped(
        {"a.xlsx": xlsx(sheet("One Fund")), "b.xlsx": xlsx(sheet("Two Fund")), "c.txt": b"x"}
    )
    assert [p.scheme for p in read_bytes(content, "f.zip")] == ["One Fund", "Two Fund"]


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b"<!doctype html><html>", "is a web page"),
        (b"hello", "is not an Excel file"),
        (b"PK\x03\x04 damaged", "damaged"),
        (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1 damaged", "could not be opened as .xls"),
        (zipped({"a.txt": b"x"}), "without any Excel file"),
        (BINARY, r"binary .xlsb format.*save it as .xlsx"),
        (xlsx([("Risk-o-meter",)]), "no portfolio table"),
        (xlsx(sheet(scheme="")), "No scheme name"),
        (xlsx(sheet(day="month end")), "No portfolio date"),
        (xlsx(sheet(extra=[("X", RIL, "Oil", "12 units", 1, 1)])), "not a number in .* row 9"),
    ],
)
def test_an_unreadable_file_says_why(content, message):
    with pytest.raises(ParseError, match=message):
        read_bytes(content, "f")
