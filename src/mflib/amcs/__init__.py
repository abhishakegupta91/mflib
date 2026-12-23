"""The fund houses mflib knows, one class each. Add a new one to ``_ALL``."""

from __future__ import annotations

from mflib.amcs.base import Amc, ManualAmc, Month
from mflib.amcs.dsp import Dsp
from mflib.amcs.franklin import Franklin
from mflib.amcs.manual import AdityaBirla, Axis, Hdfc, Icici, Kotak, Nippon, Tata
from mflib.amcs.mirae import Mirae
from mflib.amcs.motilal import Motilal
from mflib.amcs.ppfas import Ppfas
from mflib.amcs.quant import Quant
from mflib.amcs.sbi import Sbi
from mflib.amcs.uti import Uti
from mflib.exceptions import UnknownFundHouseError

__all__ = ["Amc", "ManualAmc", "Month", "get_amc", "list_amcs"]

_ALL: tuple[type[Amc], ...] = (
    AdityaBirla,
    Axis,
    Dsp,
    Franklin,
    Hdfc,
    Icici,
    Kotak,
    Mirae,
    Motilal,
    Nippon,
    Ppfas,
    Quant,
    Sbi,
    Tata,
    Uti,
)
_BY_CODE = {amc.code: amc for amc in _ALL}


def list_amcs() -> list[Amc]:
    """Return every fund house mflib knows, by code."""
    return [_BY_CODE[code]() for code in sorted(_BY_CODE)]


def get_amc(code: str) -> Amc:
    """Return the fund house with this code, in any letter case.

    Raises:
        UnknownFundHouseError: No fund house has the code.
    """
    try:
        return _BY_CODE[code.strip().upper()]()
    except KeyError:
        raise UnknownFundHouseError(
            f"No fund house has the code {code!r}.", hint=f"Known codes: {', '.join(_BY_CODE)}."
        ) from None
