"""Checks against the real sites, one request each: ``pytest -m live``. Not run in CI."""

import pytest

import mflib


@pytest.mark.live
@pytest.mark.parametrize("amc", [a.code for a in mflib.list_amcs() if a.automatic])
def test_a_real_month(amc):
    portfolios = mflib.get_portfolios(amc, "2026-11")
    holdings = [h for p in portfolios for h in p.holdings]
    assert len(portfolios) >= 7
    assert len(holdings) >= 500
    assert sum(h.isin.startswith("INE") for h in holdings) > 100
