from datetime import date

import pytest

from mflib import Holding, InvalidInputError, Portfolio, compare
from mflib.compare import CHANGE_COLUMNS

HDFC, TCS, ZF = "INE040A01034", "INE467B01029", "INE342J01019"
OLD_ISIN, NEW_ISIN = "INE682M01012", "INE682M01020"
AUG, NOV = date(2026, 8, 31), date(2026, 11, 30)


def fund(day, *lines, scheme="A Fund"):
    """A portfolio from (isin, quantity, price) or a ready Holding."""
    made = [
        x if isinstance(x, Holding) else Holding(x[0], x[0], None, x[1], x[1] * x[2] / 1e5, 1.0)
        for x in lines
    ]
    return Portfolio(scheme, day, tuple(made))


def actions(before, after, **options):
    table = compare(before, after, **options).table
    return dict(zip(table["isin"], table["action"], strict=True))


@pytest.mark.parametrize(
    ("was", "now", "action"),
    [(100, 150, "increased"), (100, 60, "reduced"), (100, 100, "unchanged")],
)
def test_a_share_held_on_both_dates(was, now, action):
    row = compare([fund(AUG, (HDFC, was, 10))], [fund(NOV, (HDFC, now, 10))]).table.iloc[0]
    assert (row.action, row.quantity_change, row.quantity_change_pct) == (
        action,
        now - was,
        now - was,
    )


def test_new_and_exited_shares():
    result = compare([fund(AUG, (HDFC, 100, 10))], [fund(NOV, (TCS, 50, 10))])
    rows = result.table.set_index("isin")
    assert tuple(result.table.columns) == CHANGE_COLUMNS
    assert (rows.action[TCS], rows.quantity_before[TCS], rows.weight_before[TCS]) == ("new", 0, 0)
    assert (rows.action[HDFC], rows.quantity_after[HDFC], rows.quantity_change[HDFC]) == (
        "exited", 0, -100,
    )  # fmt: skip


def test_debt_and_derivatives_are_left_out():
    future = Holding(HDFC, "HDFC Future", quantity=-500.0, is_derivative=True)
    lines = [(HDFC, 100, 10), ("INE775A08105", 5, 10), ("IN0020250018", 5, 10), future]
    foreign, units, reit = ("US29414B1044", 5, 10), ("INF200K01UT4", 5, 10), ("INE041025011", 5, 10)
    found = actions([fund(AUG, *lines)], [fund(NOV, *lines[:1], foreign, units, reit)])
    assert found == {HDFC: "unchanged", foreign[0]: "new", units[0]: "new", reit[0]: "new"}


def test_lines_of_one_share_are_added_up():
    before = fund(AUG, (HDFC, 100, 10))
    assert actions([before], [fund(NOV, (HDFC, 60, 10), (HDFC, 40, 10))]) == {HDFC: "unchanged"}


def test_a_new_isin_is_not_a_sale_and_a_purchase():
    before, after = [fund(AUG, (OLD_ISIN, 100, 1000))], [fund(NOV, (NEW_ISIN, 500, 210))]
    result = compare(before, after)
    assert result.needs_factor == (NEW_ISIN,)
    assert list(result.table["action"]) == ["unclear"]
    assert result.table["quantity_change"].isna().all()
    for isin in (OLD_ISIN, NEW_ISIN):
        assert actions(before, after, factors={isin: 5}) == {NEW_ISIN: "unchanged"}
        assert not compare(before, after, factors={isin: 5}).needs_factor


@pytest.mark.parametrize(
    ("now", "price", "action"),
    [
        (600, 150, "unclear"),  # a 5:1 bonus
        (650, 150, "unclear"),  # a bonus and a purchase
        (150, 680, "unclear"),  # a 1:2 bonus
        (150, 950, "increased"),  # half as many again, at about the same price
        (90, 700, "reduced"),  # a fall without a bonus
    ],
)
def test_a_bonus_is_noticed_by_its_price(now, price, action):
    assert actions([fund(AUG, (ZF, 100, 1000))], [fund(NOV, (ZF, now, price))]) == {ZF: action}


def test_a_few_shares_more_are_not_a_bonus():
    assert actions([fund(AUG, (ZF, 4, 1000))], [fund(NOV, (ZF, 5, 800))]) == {ZF: "increased"}


def test_a_scheme_that_kept_its_quantity_rules_a_bonus_out():
    before = [fund(AUG, (ZF, 100, 1000)), fund(AUG, (ZF, 70, 1000), scheme="B Fund")]
    after = [fund(NOV, (ZF, 200, 480)), fund(NOV, (ZF, 70, 480), scheme="B Fund")]
    result = compare(before, after)
    assert (list(result.table["action"]), result.needs_factor) == (["increased", "unchanged"], ())


def test_a_factor_is_applied_and_fractions_of_a_share_ignored():
    before, after = [fund(AUG, (ZF, 101, 900))], [fund(NOV, (ZF, 151, 600))]
    assert actions(before, after, factors={ZF: 1.5}) == {ZF: "unchanged"}
    assert actions(before, after, factors={ZF: 1}) == {ZF: "increased"}


def test_a_missing_quantity_is_unclear_but_needs_no_factor():
    result = compare([fund(AUG, (HDFC, 100, 10))], [fund(NOV, Holding(HDFC, "HDFC Bank"))])
    assert (list(result.table["action"]), result.needs_factor) == (["unclear"], ())


@pytest.mark.parametrize(
    ("was", "now", "noted"),
    [
        ("X Mid Cap Fund.", "X MID CAP FUND", False),
        ("X S&P BSE Quality ETF", "X BSE Quality ETF", False),
        ("X PSU & Bank", "X PSU and Bank Debt (Erstwhile known as X PSU & Bank)", True),
        ("X Savings Fund", "X Money Market Fund (Ex:X Savings Fund )", True),
        ("X Floater", "X Floating Rates Fund (Formerly known as X Floater)", True),
        ("X Multi Cap Fund (Ex X Multi Cap Fund)", "X Multi Cap Fund", True),
    ],
)  # fmt: skip
def test_schemes_are_matched_through_a_change_of_name(was, now, noted):
    line = (HDFC, 100, 10)
    result = compare([fund(AUG, line, scheme=was)], [fund(NOV, line, scheme=now)])
    assert list(result.table["scheme"]) == [now]
    assert result.renamed == (((was, now),) if noted else ())


def test_a_name_taken_over_by_another_scheme_follows_the_former_name():
    line = (HDFC, 100, 10)
    before = [fund(AUG, line, scheme=s) for s in ("X Short Fund", "X Low Fund")]
    after = [
        fund(NOV, line, scheme="X Short Fund (Formerly known as X Low Fund)"),
        fund(NOV, line, scheme="X Term Fund (Formerly known as X Short Fund)"),
    ]
    assert compare(before, after).renamed == (
        ("X Low Fund", after[0].scheme),
        ("X Short Fund", after[1].scheme),
    )


def test_other_schemes_are_listed_not_guessed():
    before = [fund(AUG, scheme="X Old"), fund(AUG, (HDFC, 100, 10))]
    after = [fund(NOV, scheme="X New"), fund(NOV, (HDFC, 100, 10))]
    result = compare(before, after)
    assert (result.only_before, result.only_after) == (("X Old",), ("X New",))
    told = compare(before, after, renamed={"X Old": "X New"})
    assert (told.only_before, told.only_after, told.renamed) == ((), (), (("X Old", "X New"),))


@pytest.mark.parametrize(
    ("before", "after", "options", "message"),
    [
        ([], [fund(NOV)], {}, "`before` has no portfolios"),
        ([fund(AUG), fund(AUG)], [fund(NOV)], {}, "twice"),
        ([fund(NOV)], [fund(AUG)], {}, "is not earlier than"),
        ([fund(AUG)], [fund(NOV)], {"factors": {ZF: 0}}, "above zero"),
        ([fund(AUG)], [fund(NOV)], {"renamed": {"B": "C"}}, "no such pair"),
    ],
)
def test_unusable_input_is_refused(before, after, options, message):
    with pytest.raises(InvalidInputError, match=message):
        compare(before, after, **options)
