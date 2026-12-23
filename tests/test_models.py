import dataclasses
from datetime import date

import pytest

from mflib.models import COLUMNS, Holding, Portfolio, to_frame

P = Portfolio("A Fund", date(2026, 11, 30), (Holding("INE040A01034", "HDFC Bank", quantity=5.0),))


def test_frame_has_one_row_per_holding_and_fixed_columns():
    frame = to_frame([P, P])
    assert (tuple(frame.columns), len(frame), frame.quantity.sum()) == (COLUMNS, 2, 10.0)


def test_types_are_the_same_with_missing_values_or_no_rows():
    bare = Portfolio("B", date(2026, 11, 30), (Holding("INE040A01034", "HDFC Bank"),))
    expected = to_frame([P]).dtypes[["as_of", "quantity", "weight_pct", "is_derivative"]]
    for frame in (to_frame([]), to_frame([bare])):
        assert tuple(frame.columns) == COLUMNS
        assert (frame.dtypes[expected.index].map(lambda t: t.kind) == [*"Mffb"]).all()


def test_results_cannot_be_changed_by_accident():
    with pytest.raises(dataclasses.FrozenInstanceError):
        P.scheme = "B"
