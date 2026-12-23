"""Reading single cells: ISINs, numbers and dates as fund houses write them."""

from __future__ import annotations

import re
from datetime import date, datetime

_ISIN = re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")
_NUMBER = re.compile(r"\(?-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?\)?")
_MONTHS = {
    m: i
    for i, m in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1
    )
}
_MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
_DAY_FIRST = re.compile(
    rf"\b(\d{{1,2}})(?:st|nd|rd|th)?[\s\-/.,]*{_MONTH}[\s\-/.,]*(\d{{4}})", re.I
)
_MONTH_FIRST = re.compile(
    rf"\b{_MONTH}[\s\-/.]*(\d{{1,2}})(?:st|nd|rd|th)?[\s\-/.,]*(\d{{4}})", re.I
)
_NUMERIC = re.compile(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\b")


def text(value: object) -> str:
    """Return a cell as one line of text, empty for a blank cell."""
    return "" if value is None else " ".join(str(value).split())


def looks_like_isin(value: object) -> bool:
    """Tell whether a cell has the shape of an ISIN, whatever its check digit."""
    return _ISIN.fullmatch(text(value).upper()) is not None


def isin_is_valid(isin: str) -> bool:
    """Tell whether an ISIN's check digit is right (Luhn over letters as numbers)."""
    if not _ISIN.fullmatch(isin):
        return False
    digits = "".join(str(int(c, 36)) for c in isin)
    total = 0
    for i, char in enumerate(reversed(digits)):
        n = int(char) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def number(value: object) -> float | None:
    """Return a cell as a number, or None for a blank, "NIL", "-", "#" and the like.

    Raises:
        ValueError: The cell holds digits but is not a number, so guessing would be wrong.
    """
    if isinstance(value, bool):
        raise ValueError(f"{value!r} is not a number")
    if isinstance(value, (int, float)):
        return None if value != value else float(value)
    raw = text(value).replace(",", "").strip("%*#$^@~ ")
    if not any(c.isdigit() for c in raw):
        return None
    if not _NUMBER.fullmatch(raw):
        raise ValueError(f"{text(value)!r} is not a number")
    negative = raw.startswith("(") and raw.endswith(")")
    result = float(raw.strip("()"))
    return -result if negative else result


def find_date(value: object) -> date | None:
    """Return the first date in a cell, day before month when it is all digits."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = text(value)
    try:
        if m := _DAY_FIRST.search(raw):
            return date(int(m[3]), _MONTHS[m[2].lower()], int(m[1]))
        if m := _MONTH_FIRST.search(raw):
            return date(int(m[3]), _MONTHS[m[1].lower()], int(m[2]))
        if m := _NUMERIC.search(raw):
            return date(int(m[3]), int(m[2]), int(m[1]))
    except ValueError:
        return None
    return None
