"""Opening a downloaded file: .xlsx, .xls or a ZIP of them, told apart by content.

Fund houses name .xlsx files .xls, and serve web pages with status 200, so the extension is
never trusted.
"""

from __future__ import annotations

import io
import warnings
import zipfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import openpyxl
import xlrd

from mflib.exceptions import ParseError

Row = tuple[object, ...]

_ZIP = b"PK\x03\x04"
_OLD_EXCEL = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
# Far above any real disclosure (the largest seen is 14 MB); stops a "zip bomb".
_MAX_UNPACKED_BYTES = 500 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class Sheet:
    """One sheet's cells, with the name to use when reporting a problem."""

    label: str
    rows: Sequence[Row]


def sheets(content: bytes, name: str) -> Iterator[Sheet]:
    """Yield every sheet of a workbook, or of every workbook in a ZIP.

    Args:
        content: The file's bytes.
        name: The file's name, used in messages.

    Raises:
        ParseError: The bytes are not a readable Excel file or ZIP.
    """
    if content.startswith(_OLD_EXCEL):
        yield from _old_excel(content, name)
    elif content.startswith(_ZIP):
        yield from _zip_or_xlsx(content, name)
    elif content.lstrip()[:1] == b"<":
        raise ParseError(
            f"{name} is a web page, not a workbook.",
            hint="The link has probably moved, or the site answered with an error page.",
        )
    else:
        raise ParseError(f"{name} is not an Excel file or a ZIP of them.")


def _zip_or_xlsx(content: bytes, name: str) -> Iterator[Sheet]:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if sum(i.file_size for i in archive.infolist()) > _MAX_UNPACKED_BYTES:
                raise ParseError(f"{name} unpacks to more than 500 MB, so it was not opened.")
            members = archive.namelist()
            if "[Content_Types].xml" not in members:
                books = [
                    m
                    for m in members
                    if m.lower().endswith((".xls", ".xlsx", ".xlsm"))
                    and not m.rsplit("/", 1)[-1].startswith("._")  # what a Mac adds to a ZIP
                ]
                if not books:
                    raise ParseError(f"{name} is a ZIP without any Excel file.")
                for member in books:
                    yield from sheets(archive.read(member), f"{name}/{member}")
                return
            if "xl/workbook.bin" in members:
                raise ParseError(
                    f"{name} is in the binary .xlsb format, which mflib does not read.",
                    hint="Open it in Excel, save it as .xlsx and pass that to mflib.read_file().",
                )
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError) as error:
        raise ParseError(f"{name} is damaged or password-protected: {error}") from error
    yield from _xlsx(content, name)


def _xlsx(content: bytes, name: str) -> Iterator[Sheet]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # openpyxl warns about styles; only values matter here
        try:
            book = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        except Exception as error:  # openpyxl lets many kinds through for a damaged file
            raise ParseError(f"{name} could not be opened as .xlsx: {error}") from error
        try:
            for sheet in book.worksheets:
                sheet.reset_dimensions()  # some files state a wrong size and lose rows
                rows = [tuple(r) for r in sheet.iter_rows(values_only=True)]
                yield Sheet(f"{name}[{sheet.title}]", rows)
        finally:
            book.close()


def _old_excel(content: bytes, name: str) -> Iterator[Sheet]:
    try:
        book = xlrd.open_workbook(file_contents=content, on_demand=True, logfile=io.StringIO())
    except Exception as error:  # xlrd lets many kinds through for a damaged file
        raise ParseError(f"{name} could not be opened as .xls: {error}") from error
    for title in book.sheet_names():
        sheet = book.sheet_by_name(title)
        rows = [
            tuple(_old_cell(c, book.datemode) for c in sheet.row(i)) for i in range(sheet.nrows)
        ]
        yield Sheet(f"{name}[{title}]", rows)
        book.unload_sheet(title)


def _old_cell(cell: xlrd.sheet.Cell, datemode: int) -> object:
    if cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK, xlrd.XL_CELL_ERROR):
        return None
    if cell.ctype == xlrd.XL_CELL_DATE:
        try:
            return xlrd.xldate_as_datetime(cell.value, datemode)
        except (ValueError, OverflowError):
            return cell.value
    return cell.value
