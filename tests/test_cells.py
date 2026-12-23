from datetime import date, datetime

import pytest

from mflib._cells import find_date, isin_is_valid, number


@pytest.mark.parametrize("isin", ["INE040A01034", "INE002A01018", "US02079K3059"])
def test_real_isins_pass_the_check_digit(isin):
    assert isin_is_valid(isin)


@pytest.mark.parametrize("isin", ["INE040A01035", "INE040A0103", "", "ine040a01034"])
def test_a_wrong_isin_fails(isin):
    assert not isin_is_valid(isin)


@pytest.mark.parametrize(
    ("cell", "expected"),
    [(5, 5.0), ("1,23,456.50", 123456.5), ("4.39%", 4.39), ("(12.5)", -12.5), ("-0.06", -0.06),
     ("NIL", None), ("#", None), ("*", None), ("-", None), (None, None), (float("nan"), None),
     ("0.00^", 0.0)],
)  # fmt: skip
def test_numbers_as_fund_houses_write_them(cell, expected):
    assert number(cell) == expected


@pytest.mark.parametrize("cell", ["12 units", "1.2.3", True])
def test_an_unclear_number_is_an_error_not_a_guess(cell):
    with pytest.raises(ValueError, match="not a number"):
        number(cell)


@pytest.mark.parametrize(
    "cell",
    ["Portfolio as on 30-Nov-2026", "as on November 30, 2026", "as on November 30,2026",
     "AS ON 30 Nov 2026", "as on 30th November 2026", "30/11/2026", datetime(2026, 11, 30),
     date(2026, 11, 30)],
)  # fmt: skip
def test_dates_as_fund_houses_write_them(cell):
    assert find_date(cell) == date(2026, 11, 30)


@pytest.mark.parametrize("cell", [None, "Banks", "31 Feb 2026", 46000])
def test_no_date(cell):
    assert find_date(cell) is None
