import pytest
from books import sheet, xlsx

import mflib


def test_read_file(tmp_path):
    path = tmp_path / "wrong-extension.xls"
    path.write_bytes(xlsx(sheet()))
    (portfolio,) = mflib.read_file(path)
    assert len(portfolio.to_frame()) == 2
    assert portfolio.source.startswith("wrong-extension.xls[")


def test_a_missing_file_is_named(tmp_path):
    with pytest.raises(mflib.InvalidInputError, match=r"no file at .*gone\.xlsx"):
        mflib.read_file(tmp_path / "gone.xlsx")
