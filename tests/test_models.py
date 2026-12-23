import dataclasses
from datetime import date

import pytest

from mflib.models import COLUMNS, Holding, Portfolio, to_frame

P = Portfolio("A Fund", date(2026, 11, 30), (Holding("INE040A01034", "HDFC Bank", quantity=5.0),))


def test_frame_has_one_row_per_holding_and_fixed_columns():
    frame = to_frame([P, P])
    assert (tuple(frame.columns), len(frame), frame.quantity.sum()) == (COLUMNS, 2, 10.0)


def test_an_empty_frame_keeps_its_columns():
    assert tuple(to_frame([]).columns) == COLUMNS


def test_results_cannot_be_changed_by_accident():
    with pytest.raises(dataclasses.FrozenInstanceError):
        P.scheme = "B"
