"""Helpers for reading the lists of files that fund houses publish."""

from __future__ import annotations

import html
import json
import re
from typing import Any

import requests

from mflib._cells import find_date, text
from mflib.amcs.base import Month
from mflib.exceptions import SourceChangedError

_LINK = re.compile(r"""<a\s[^>]*?href=["']([^"']+)["'][^>]*>(.*?)</a>""", re.I | re.S)
_TAG = re.compile(r"<[^>]+>")
_MONTH_YEAR = re.compile(
    r"(?<![a-z])(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[\s,.-]*(\d{4})(?!\d)", re.I
)
_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


def links(page: str) -> list[tuple[str, str]]:
    """Return every link in some HTML as (label, address), in order."""
    return [
        (text(html.unescape(_TAG.sub(" ", label))), html.unescape(href).strip())
        for href, label in _LINK.findall(page)
    ]


def month_in(label: str) -> Month | None:
    """Return the month a label names, from "30th November 2026" or just "November 2026"."""
    label = label.replace("_", " ")
    if day := find_date(label):
        return Month(day.year, day.month)
    if m := _MONTH_YEAR.search(label):
        return Month(int(m[2]), _MONTHS.index(m[1].lower()) + 1)
    return None


def json_field(response: requests.Response, field: str, page: str) -> Any:
    """Return one field of a JSON answer.

    Raises:
        SourceChangedError: The answer is not JSON, or has no such field.
    """
    try:
        return json.loads(response.text)[field]
    except (ValueError, KeyError, TypeError) as error:
        raise SourceChangedError(
            f"The file list is not in the expected form ({type(error).__name__}).", url=page
        ) from error
