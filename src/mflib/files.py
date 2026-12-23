"""Reading a file the user already has."""

from __future__ import annotations

from os import PathLike
from pathlib import Path

from mflib._reader import read_bytes
from mflib.exceptions import InvalidInputError
from mflib.models import Portfolio


def read_file(path: str | PathLike[str]) -> list[Portfolio]:
    """Read every scheme's portfolio from a file downloaded from a fund house.

    Meant for the fund houses mflib cannot download from, but not limited to them.

    Args:
        path: An .xls or .xlsx monthly portfolio, or a ZIP of them.

    Returns:
        One portfolio per scheme, in the file's order.

    Raises:
        InvalidInputError: There is no file at ``path``.
        ParseError: The file is not a portfolio, or cannot be read without guessing.

    Example:
        >>> portfolios = mflib.read_file("NIMF-MONTHLY-PORTFOLIO-30-Nov-26.xls")  # doctest: +SKIP
        >>> portfolios[0].to_frame()  # doctest: +SKIP
    """
    file = Path(path)
    if not file.is_file():
        raise InvalidInputError(f"There is no file at {file}.")
    return read_bytes(file.read_bytes(), file.name)
