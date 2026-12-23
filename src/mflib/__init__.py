"""Indian mutual fund portfolio holdings, from the fund houses' own monthly disclosures."""

import logging

from mflib._http import HttpClient
from mflib._version import __version__
from mflib.amcs import Amc, get_amc, list_amcs
from mflib.api import get_changes, get_portfolios
from mflib.compare import Comparison, compare
from mflib.exceptions import (
    AccessDeniedError,
    FetchError,
    InvalidInputError,
    ManualDownloadError,
    MflibError,
    NetworkError,
    ParseError,
    PortfolioNotFoundError,
    SourceChangedError,
    UnknownFundHouseError,
)
from mflib.files import read_file
from mflib.models import Holding, Portfolio, to_frame

__all__ = [
    "AccessDeniedError",
    "Amc",
    "Comparison",
    "FetchError",
    "Holding",
    "HttpClient",
    "InvalidInputError",
    "ManualDownloadError",
    "MflibError",
    "NetworkError",
    "ParseError",
    "Portfolio",
    "PortfolioNotFoundError",
    "SourceChangedError",
    "UnknownFundHouseError",
    "__version__",
    "compare",
    "get_amc",
    "get_changes",
    "get_portfolios",
    "list_amcs",
    "read_file",
    "to_frame",
]

# A library never decides where logs go; the application does.
logging.getLogger("mflib").addHandler(logging.NullHandler())
