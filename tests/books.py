"""Small made-up workbooks in the layouts fund houses use. No real file is kept in the repo."""

import io
import zipfile

import openpyxl

HDFC, ICICI, RIL = "INE040A01034", "INE090A01021", "INE002A01018"
HEADER = (
    "Name of the Instrument", "ISIN", "Industry / Rating", "Quantity",
    "Market/Fair Value (Rs. in Lakhs)", "% to Net Assets",
)  # fmt: skip


def sheet(scheme="A Flexi Cap Fund", day="November 30, 2026", scale=1.0, extra=()):
    """One scheme holding 60% HDFC Bank and 30% ICICI Bank of 1,000 lakh."""
    return [
        (scheme,),
        (f"Monthly Portfolio Statement as on {day}",),
        (),
        HEADER,
        ("Equity & Equity related",),
        ("HDFC Bank Limited", HDFC, "Banks", "1,000", 600, 60 * scale),
        ("ICICI Bank Limited", ICICI, "Banks", 500, 300, 30 * scale),
        ("Sub Total", None, None, None, 900, 90 * scale),
        *extra,
        ("GRAND TOTAL", None, None, None, 1000, 100 * scale),
    ]


def xlsx(*sheets):
    book = openpyxl.Workbook()
    book.remove(book.active)
    for rows in sheets:
        page = book.create_sheet()
        for row in rows:
            page.append(row)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def zipped(files):
    """A ZIP of {name: content}."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return out.getvalue()
