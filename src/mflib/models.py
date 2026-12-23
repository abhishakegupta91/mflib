"""What mflib returns: portfolios made of holdings, the same shape for every fund house."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date

import pandas as pd

COLUMNS = (
    "scheme",
    "as_of",
    "isin",
    "name",
    "industry",
    "quantity",
    "market_value_lakh",
    "weight_pct",
    "section",
    "is_derivative",
)


@dataclass(frozen=True, slots=True)
class Holding:
    """One line of a portfolio that carries an ISIN.

    Attributes:
        isin: The security's ISIN.
        name: The security's name as the fund house writes it.
        industry: Industry for shares, credit rating for debt, as printed.
        quantity: For shares, the number held, not adjusted for later splits or bonuses. For
            debt it is as printed, and fund houses differ: some count securities, others print
            rupees of face value. Compare debt by market value instead.
        market_value_lakh: Market value in lakh rupees.
        weight_pct: Share of the scheme's net assets, in percent (4.39 means 4.39%). None where
            the fund house prints a symbol instead of a number, usually for tiny positions.
        section: Heading the line stands under, such as "Equity & Equity related".
        is_derivative: True for a future or option. Some fund houses print these with the ISIN
            of the underlying share, so leave them out when counting shares held.
    """

    isin: str
    name: str
    industry: str | None = None
    quantity: float | None = None
    market_value_lakh: float | None = None
    weight_pct: float | None = None
    section: str | None = None
    is_derivative: bool = False


@dataclass(frozen=True, slots=True)
class Portfolio:
    """One scheme's holdings on one date.

    Attributes:
        scheme: Scheme name as printed.
        as_of: Date of the portfolio.
        holdings: Its lines, in the file's order.
        net_assets_lakh: Net assets in lakh rupees, when the file states them.
        source: Where it was read from: file name and sheet.
        warnings: Doubts found while reading; empty when every check passed.
    """

    scheme: str
    as_of: date
    holdings: tuple[Holding, ...]
    net_assets_lakh: float | None = None
    source: str = ""
    warnings: tuple[str, ...] = field(default=())

    def to_frame(self) -> pd.DataFrame:
        """Return the holdings as a table, one row per holding."""
        return to_frame([self])


def to_frame(portfolios: Iterable[Portfolio]) -> pd.DataFrame:
    """Return the holdings of several portfolios as one table.

    The columns are always ``COLUMNS``, in that order and with the same types, whichever fund
    house the data came from and even when there are no holdings: ``as_of`` is a datetime, the
    three amounts are floats (missing ones NaN) and ``is_derivative`` is a bool.
    """
    rows = [
        (
            p.scheme,
            p.as_of,
            h.isin,
            h.name,
            h.industry,
            h.quantity,
            h.market_value_lakh,
            h.weight_pct,
            h.section,
            h.is_derivative,
        )
        for p in portfolios
        for h in p.holdings
    ]
    table = pd.DataFrame(rows, columns=list(COLUMNS))
    table["as_of"] = pd.to_datetime(table["as_of"])
    return table.astype(
        {
            "quantity": "float64",
            "market_value_lakh": "float64",
            "weight_pct": "float64",
            "is_derivative": "bool",
        }
    )
