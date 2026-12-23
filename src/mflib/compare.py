"""What changed between two sets of portfolios: bought, sold, or held."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from fractions import Fraction

import pandas as pd

from mflib.exceptions import InvalidInputError
from mflib.models import Portfolio

CHANGE_COLUMNS = (
    "scheme",
    "isin",
    "name",
    "action",
    "quantity_before",
    "quantity_after",
    "quantity_change",
    "quantity_change_pct",
    "weight_before",
    "weight_after",
    "value_before_lakh",
    "value_after_lakh",
)

# Characters 8 and 9 of an Indian company's ISIN say what the security is:
# shares, preference-type shares, and units of infrastructure and real estate trusts.
_SHARE_TYPES = {"01", "20", "23", "25"}
_FORMER = re.compile(r"\(\s*(?:erstwhile|formerly|previously|ex)\b[\s:.-]*(?:known as)?(.*)", re.I)
# Shares after a common bonus issue for each share before: 1:4, 1:3, 1:2, 1:1 and so on.
_BONUSES = [Fraction(n, d) for n, d in ((5, 4), (4, 3), (3, 2), (5, 2))]
_BONUSES += [Fraction(n) for n in (2, 3, 4, 5, 6, 10, 11)]


@dataclass(frozen=True, slots=True)
class Comparison:
    """What changed between two dates.

    Attributes:
        table: One row per scheme and security, with the columns ``CHANGE_COLUMNS``. ``action`` is
            "new", "increased", "reduced", "exited", "unchanged" or "unclear".
        needs_factor: ISINs whose rows are "unclear" because a split or bonus looks likely. Pass
            their factors to :func:`compare` to settle them.
        renamed: Schemes matched under two names, as (before, after).
        only_before: Schemes with no match in the later portfolios: closed, merged or renamed.
        only_after: Schemes with no match in the earlier portfolios: launched or renamed.
    """

    table: pd.DataFrame
    needs_factor: tuple[str, ...] = ()
    renamed: tuple[tuple[str, str], ...] = ()
    only_before: tuple[str, ...] = ()
    only_after: tuple[str, ...] = ()


@dataclass(slots=True)
class _Position:
    """One security in one scheme on one date; several lines of it are added up."""

    name: str = ""
    quantity: float | None = 0.0
    weight: float | None = 0.0
    value: float | None = 0.0


_Book = dict[str, _Position]


@dataclass(slots=True)
class _Moves:
    """How one security moved across every scheme that held it on both dates."""

    ratios: list[float] = field(default_factory=list)
    exact: list[bool] = field(default_factory=list)  # enough shares for a ratio to mean much
    before: list[float] = field(default_factory=lambda: [0.0, 0.0])
    after: list[float] = field(default_factory=lambda: [0.0, 0.0])


def compare(
    before: Iterable[Portfolio],
    after: Iterable[Portfolio],
    *,
    factors: Mapping[str, float] | None = None,
    renamed: Mapping[str, str] | None = None,
) -> Comparison:
    """Compare the shares held by the same schemes on two dates.

    Shares, trust units, fund units and foreign shares are compared by quantity. Debt is left out,
    because it matures, and so are derivatives.

    Schemes are matched by name, including a former name printed as "(Formerly known as ...)". The
    others are listed in the result, never matched by guesswork.

    A split or bonus changes the quantity without a trade. When one looks likely and no factor is
    given, the action is "unclear" and the ISIN is listed in ``needs_factor``.

    Args:
        before: The earlier portfolios of a fund house.
        after: The later ones.
        factors: Shares after a split or bonus for each share before, by ISIN (old or new): 5 for a
            ₹10 share split into ₹2, 2 for a 1:1 bonus, 1 to say there was none.
        renamed: Schemes you know were renamed, as {name before: name after}.

    Returns:
        The changes, and what could not be compared.

    Raises:
        InvalidInputError: A side is empty or names a scheme twice, the dates are the wrong way
            round, a factor is not above zero, or ``renamed`` has an unknown scheme.

    Example:
        >>> changes = mflib.compare(august, november)  # doctest: +SKIP
        >>> changes.table.query("action == 'new'")  # doctest: +SKIP
    """
    factors = dict(factors or {})
    if bad := [isin for isin, factor in factors.items() if not 0 < factor < float("inf")]:
        raise InvalidInputError(f"The factor of {bad[0]} must be a number above zero.")
    old, new = _by_name(before, "before"), _by_name(after, "after")
    pairs = _match(old, new, renamed or {})
    for a, b in pairs:
        if old[a].as_of >= new[b].as_of:
            raise InvalidInputError(
                f"{b}: {old[a].as_of} is not earlier than {new[b].as_of}.",
                hint="Pass the earlier portfolios first.",
            )

    books = [(b, _book(old[a]), _book(new[b])) for a, b in pairs]
    successors = _new_isins(books)
    for _, held, _ in books:
        for isin in successors.keys() & held.keys():
            held[successors[isin]] = held.pop(isin)
    for isin, successor in successors.items():
        if isin in factors:
            factors.setdefault(successor, factors[isin])
    doubtful = _likely_splits(books, set(successors.values())) - factors.keys()

    rows, unclear = [], set()
    for scheme, held, holds in books:
        for isin in dict.fromkeys([*holds, *held]):
            row = _row(held.get(isin), holds.get(isin), factors.get(isin, 1), isin in doubtful)
            if row[1] == "unclear" and isin in doubtful:
                unclear.add(isin)
            rows.append((scheme, isin, *row))
    table = pd.DataFrame(rows, columns=list(CHANGE_COLUMNS))
    numbers = CHANGE_COLUMNS[4:]
    matched_old, matched_new = {a for a, _ in pairs}, {b for _, b in pairs}
    return Comparison(
        table=table.astype(dict.fromkeys(numbers, "float64")),
        needs_factor=tuple(sorted(unclear)),
        renamed=tuple((a, b) for a, b in pairs if _key(a) != _key(b)),
        only_before=tuple(name for name in old if name not in matched_old),
        only_after=tuple(name for name in new if name not in matched_new),
    )


def _by_name(portfolios: Iterable[Portfolio], side: str) -> dict[str, Portfolio]:
    result: dict[str, Portfolio] = {}
    for portfolio in portfolios:
        if portfolio.scheme in result:
            raise InvalidInputError(
                f"{portfolio.scheme} is in `{side}` twice.", hint="Pass one date on each side."
            )
        result[portfolio.scheme] = portfolio
    if not result:
        raise InvalidInputError(f"`{side}` has no portfolios.")
    return result


def _key(name: str) -> str:
    """A name without the differences that mean nothing: case, spaces, punctuation, "S&P"."""
    name = re.sub(r"\bs\s*&\s*p\b", "", name.casefold()).replace("&", "and")
    return "".join(ch for ch in name if ch.isalnum())


def _names(name: str) -> tuple[str, str]:
    """Return the keys of a scheme's present name and of the former one it mentions, if any."""
    former = _FORMER.search(name)
    return (_key(name[: former.start()]), _key(former[1])) if former else (_key(name), "")


def _match(
    old: Mapping[str, Portfolio], new: Mapping[str, Portfolio], renamed: Mapping[str, str]
) -> list[tuple[str, str]]:
    """Pair schemes: as told, then by full name, by former name and by present name."""
    for a, b in renamed.items():
        if a not in old or b not in new:
            raise InvalidInputError(f"`renamed` has {a!r}: {b!r}, but there is no such pair.")
    pairs = {b: a for a, b in renamed.items()}
    rounds = (
        (_key, _key),
        (lambda a: _names(a)[0], lambda b: _names(b)[1]),
        (lambda a: _names(a)[0], lambda b: _names(b)[0]),
    )
    for key_old, key_new in rounds:
        left, right = defaultdict(list), defaultdict(list)
        for a in old.keys() - set(pairs.values()):
            left[key_old(a)].append(a)
        for b in new.keys() - pairs.keys():
            right[key_new(b)].append(b)
        for key in (left.keys() & right.keys()) - {""}:
            if len(left[key]) == len(right[key]) == 1:
                pairs[right[key][0]] = left[key][0]
    return [(pairs[b], b) for b in new if b in pairs]


def _is_share(isin: str) -> bool:
    if isin.startswith("INE"):
        return isin[7:9] in _SHARE_TYPES
    return isin.startswith(("INF", "IN9")) or not isin.startswith("IN")


def _add(a: float | None, b: float | None) -> float | None:
    return None if a is None or b is None else a + b


def _book(portfolio: Portfolio) -> _Book:
    book: _Book = {}
    for h in portfolio.holdings:
        if h.is_derivative or not _is_share(h.isin):
            continue
        position = book.setdefault(h.isin, _Position(h.name))
        position.quantity = _add(position.quantity, h.quantity)
        position.weight = _add(position.weight, h.weight_pct)
        position.value = _add(position.value, h.market_value_lakh)
    return book


def _new_isins(books: list[tuple[str, _Book, _Book]]) -> dict[str, str]:
    """Find shares that got a new ISIN, which a split does: same company, one gone, one new."""
    held = {isin for _, book, _ in books for isin in book}
    holds = {isin for _, _, book in books for isin in book}
    gone: defaultdict[str, list[str]] = defaultdict(list)
    come: defaultdict[str, list[str]] = defaultdict(list)
    for isins, found in ((held - holds, gone), (holds - held, come)):
        for isin in isins:
            if isin.startswith("INE") and isin[7:9] == "01":
                found[isin[:9]].append(isin)
    return {
        gone[company][0]: come[company][0]
        for company in gone.keys() & come.keys()
        if len(gone[company]) == len(come[company]) == 1
    }


def _likely_splits(books: list[tuple[str, _Book, _Book]], changed: set[str]) -> set[str]:
    """Find securities whose quantity probably changed without a trade.

    A new ISIN is one sign. The other is a price that fell while no scheme kept its quantity:
    either by more than half, or with a scheme's quantity up by exactly a bonus that fits the fall.
    """
    moves: defaultdict[str, _Moves] = defaultdict(_Moves)
    for _, held, holds in books:
        for isin in held.keys() & holds.keys():
            a, b = held[isin], holds[isin]
            if a.quantity and b.quantity and a.value and b.value:
                move = moves[isin]
                move.ratios.append(b.quantity / a.quantity)
                move.exact.append(a.quantity >= 100)
                for total, side in ((move.before, a), (move.after, b)):
                    total[0] += side.value or 0
                    total[1] += side.quantity or 0
    likely = set(changed)
    for isin, move in moves.items():
        price = (move.after[0] / move.after[1]) / (move.before[0] / move.before[1])
        if price > 0.85 or any(abs(ratio - 1) < 1e-9 for ratio in move.ratios):
            continue
        fits = [float(f) for f in _BONUSES if 0.65 < price * f < 1.5]
        if price < 0.5 or any(
            abs(ratio / fit - 1) < 1e-5
            for ratio, enough in zip(move.ratios, move.exact, strict=True)
            if enough
            for fit in fits
        ):
            likely.add(isin)
    return likely


def _row(
    held: _Position | None, holds: _Position | None, factor: float, doubtful: bool
) -> tuple[str | float | None, ...]:
    """Return a row from ``name`` on; the earlier quantity is stated in today's shares."""
    a, b = held or _Position(), holds or _Position()
    was = None if a.quantity is None else a.quantity * factor
    now, change, percent = b.quantity, None, None
    if held is None:
        action = "new"
    elif holds is None:
        action = "exited"
    elif doubtful or was is None or now is None:
        action = "unclear"
    # A bonus leaves fractions of a share, which are paid out in cash.
    elif abs(now - was) < 1:
        action = "unchanged"
    else:
        action = "increased" if now > was else "reduced"
    if action != "unclear" and was is not None and now is not None:
        change = now - was
        percent = 100 * change / was if was else None
    name = b.name or a.name
    return name, action, was, now, change, percent, a.weight, b.weight, a.value, b.value
