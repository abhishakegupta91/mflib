"""Turning a fund house's sheet into portfolios.

Layouts differ in column order, wording and where the table starts, but every one seen has a
header row naming the instrument, its ISIN, quantity, market value and share of net assets.
That row is the anchor: the scheme and date are above it, the holdings below it, and a grand
total or the next header ends the table. A header with no scheme name above it continues the
previous table (UTI prints futures that way).
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import date

from mflib._cells import find_date, isin_is_valid, looks_like_isin, number, text
from mflib._workbook import Row, Sheet, sheets
from mflib.exceptions import ParseError
from mflib.models import Holding, Portfolio

_HEADINGS = {
    "isin": re.compile(r"^isin\b"),
    "name": re.compile(r"^(name of (the )?instrument|instrument name|name of (the )?security)"),
    "industry": re.compile(r"^(industry|rating|sector)"),
    "quantity": re.compile(r"^quantity"),
    "value": re.compile(r"^(market|fair|exposure)\b.*value"),
    "weight": re.compile(r"^(%|percent\w*)\s*(to|of)\s*(net|nav|aum)"),
}
_REQUIRED = ("isin", "name", "quantity", "value", "weight")
_GRAND_TOTAL = re.compile(r"^(grand total|net assets|total net assets)")
_SUBTOTAL = re.compile(r"^(sub ?-?total|total)\b")
_SCHEME_LABEL = re.compile(r"^scheme( name)?\s*:\s*(.*)$", re.I)
_SCHEME_WORDS = re.compile(
    r"\b(fund|etfs?|scheme|fofs?|plan|index|bees|fmp|fixed maturity|series)\b", re.I
)
_TWO_WORDS = re.compile(r"[A-Za-z]{3,}\W+[A-Za-z]{3,}")
_NOT_A_SCHEME = re.compile(
    r"mutual fund\W*$|^\(|^an? open|company limited|portfolio (as|statement|disclosure|of)"
    r"|monthly portfolio|back to|registered|trustee|manager",
    re.I,
)
_DERIVATIVE = re.compile(r"\b(futures?|options|derivatives?)\b", re.I)
_TITLE_ROWS = 12
_WEIGHT_TOLERANCE = 0.05  # percentage points between a printed weight and value / net assets


@dataclass(slots=True)
class _Table:
    """One table while it is being read, weights still as printed."""

    label: str
    scheme: str
    as_of: date
    holdings: list[Holding] = field(default_factory=list)
    net_assets: float | None = None
    warnings: list[str] = field(default_factory=list)


def read_bytes(content: bytes, name: str) -> list[Portfolio]:
    """Read every portfolio in a file's bytes.

    Args:
        content: An .xls or .xlsx workbook, or a ZIP of them.
        name: The file's name, used in messages and in ``Portfolio.source``.

    Raises:
        ParseError: Not a workbook, no portfolio table in it, or a table that cannot be read
            without guessing.
    """
    tables = [t for sheet in sheets(content, name) for t in _tables(sheet)]
    if not tables:
        raise ParseError(
            f"{name} has no portfolio table.",
            hint="A table needs columns for name, ISIN, quantity, market value and % of net "
            "assets. Check that this is the monthly portfolio and not another disclosure.",
        )
    fallback = _workbook_scale(tables)
    return [_finish(t, _scale(t) or fallback) for t in tables]


def _header(row: Row) -> dict[str, int] | None:
    """Return the column of each heading, or None when this is not a portfolio header."""
    found: dict[str, int] = {}
    for column, cell in enumerate(row):
        label = text(cell).lower()
        for key, pattern in _HEADINGS.items():
            if key not in found and pattern.search(label):
                found[key] = column
                break
    return found if all(key in found for key in _REQUIRED) else None


def _tables(sheet: Sheet) -> list[_Table]:
    tables: list[_Table] = []
    columns: dict[str, int] | None = None  # None while outside a table
    section: str | None = None
    titles_from = 0  # first row that can belong to the next table's title
    for index, row in enumerate(sheet.rows):
        where = f"{sheet.label} row {index + 1}"
        if header := _header(row):
            titles = sheet.rows[max(titles_from, index - _TITLE_ROWS) : index]
            columns = header if _begin(sheet.label, titles, tables) else None
            section, titles_from = None, index + 1
        elif columns is not None:
            table = tables[-1]
            cells = {k: row[c] if c < len(row) else None for k, c in columns.items()}
            label = _label(row, columns)
            has_value = bool(text(cells["value"]))
            if has_value:
                titles_from = index + 1
            if looks_like_isin(cells["isin"]):
                table.holdings.append(_holding(cells, section, where))
            elif _is_grand_total(label, table.scheme):
                table.net_assets = _number(cells["value"], where)
                columns = None
            elif label and not has_value and not _SUBTOTAL.search(label.lower()):
                section = label
    return tables


def _begin(label: str, titles: Sequence[Row], tables: list[_Table]) -> bool:
    """Start the table under these titles, and tell whether its rows should be read."""
    scheme, as_of = _scheme(titles), _date(titles)
    if tables:
        if as_of and as_of != tables[0].as_of:
            tables[-1].warnings.append(f"A second table dated {as_of} was left out.")
            return False
        if not scheme and not as_of:
            return True  # no title at all: the same scheme goes on
        as_of = as_of or tables[0].as_of
    if not scheme:
        raise ParseError(f"No scheme name found above the table in {label}.")
    if as_of is None:
        raise ParseError(f"No portfolio date found above the table in {label}.")
    tables.append(_Table(label=label, scheme=scheme, as_of=as_of))
    return True


def _is_grand_total(label: str, scheme: str) -> bool:
    """Recognise the closing row: "GRAND TOTAL", "Net Assets" or "TOTAL : <scheme name>"."""
    low = label.lower()
    return bool(_GRAND_TOTAL.search(low)) or (
        low.startswith("total") and low.partition(":")[2].strip() == scheme.lower()
    )


def _label(row: Row, columns: dict[str, int]) -> str:
    """Return the row's first text from the name column leftwards or before the numbers."""
    end = min(columns["quantity"], columns["value"])
    candidates = [text(c) for c in row[:end] if re.search(r"[A-Za-z]{3}", text(c))]
    return candidates[0] if candidates else ""


def _date(titles: Sequence[Row]) -> date | None:
    """Return the date nearest above the table."""
    return next((d for row in reversed(titles) for c in row if (d := find_date(c))), None)


def _scheme(titles: Sequence[Row]) -> str:
    for row in reversed(titles):
        cells = [text(c) for c in row if text(c)]
        for i, cell in enumerate(cells):
            if m := _SCHEME_LABEL.match(cell):
                return m[2] or (cells[i + 1] if i + 1 < len(cells) else "")
    names = [
        re.split(r"\s*\(\s*an?\s+open", text(value), flags=re.I)[0].strip()
        for row in titles
        for value in row
    ]
    names = [n for n in names if n and not _NOT_A_SCHEME.search(n)]
    if name := next((n for n in names if _SCHEME_WORDS.search(n)), ""):
        return name
    # A few names have no telling word ("Franklin India TAXSHIELD"): take the first with two words.
    return next((n for n in names if _TWO_WORDS.search(n) and not find_date(n)), "")


def _holding(cells: dict[str, object], section: str | None, where: str) -> Holding:
    industry = text(cells.get("industry"))
    return Holding(
        isin=text(cells["isin"]).upper(),
        name=text(cells["name"]),
        industry=industry or None,
        quantity=_number(cells["quantity"], where),
        market_value_lakh=_number(cells["value"], where),
        weight_pct=_number(cells["weight"], where),
        section=section,
        is_derivative=bool(_DERIVATIVE.search(section or "") or _DERIVATIVE.search(industry)),
    )


def _number(cell: object, where: str) -> float | None:
    try:
        return number(cell)
    except ValueError as error:
        raise ParseError(f"{error} in {where}.") from error


def _scale(table: _Table) -> int | None:
    """Return what turns this table's printed weights into percent: 1, 100 or None if unclear.

    Some fund houses print 4.39 for 4.39%, others store 0.0439. Value / net assets settles it.
    """
    net = table.net_assets
    if not net or net <= 0:
        return None
    votes: Counter[int] = Counter()
    for h in table.holdings:
        if h.weight_pct and h.market_value_lakh and h.weight_pct * h.market_value_lakh > 0:
            ratio = (h.market_value_lakh / net * 100) / h.weight_pct
            if 0.5 < ratio < 2:
                votes[1] += 1
            elif 50 < ratio < 200:
                votes[100] += 1
    return votes.most_common(1)[0][0] if votes else None


def _workbook_scale(tables: list[_Table]) -> int:
    """Return the scale for tables without net assets, from the workbook's fullest table."""
    if votes := Counter(s for t in tables if (s := _scale(t))):
        return votes.most_common(1)[0][0]
    return 1 if max(sum(h.weight_pct or 0 for h in t.holdings) for t in tables) > 2 else 100


def _finish(table: _Table, scale: int) -> Portfolio:
    holdings = tuple(
        h if h.weight_pct is None else replace(h, weight_pct=h.weight_pct * scale)
        for h in table.holdings
    )
    return Portfolio(
        scheme=table.scheme,
        as_of=table.as_of,
        holdings=holdings,
        net_assets_lakh=table.net_assets,
        source=table.label,
        warnings=(*table.warnings, *_doubts(holdings, table.net_assets)),
    )


def _doubts(holdings: tuple[Holding, ...], net: float | None) -> list[str]:
    doubts: list[str] = []
    if bad := [h.isin for h in holdings if not isin_is_valid(h.isin)]:
        doubts.append(f"ISIN check digit is wrong: {', '.join(bad)}.")
    total = sum(h.weight_pct or 0 for h in holdings if not h.is_derivative)
    if total > 105:
        doubts.append(f"Holdings add up to {total:.1f}% of net assets.")
    if net and net > 0:
        off = [
            h.isin
            for h in holdings
            if h.weight_pct is not None
            and h.market_value_lakh is not None
            and abs(h.market_value_lakh / net * 100 - h.weight_pct) > _WEIGHT_TOLERANCE
        ]
        if off:
            doubts.append(f"Weight does not match value / net assets: {', '.join(off[:5])}.")
    return doubts
