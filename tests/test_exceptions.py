import pickle

import pytest

from mflib import exceptions as exc

ALL = [c for c in vars(exc).values() if isinstance(c, type) and issubclass(c, exc.MflibError)]


@pytest.mark.parametrize("cls", ALL)
def test_one_except_catches_everything_and_the_message_is_complete(cls):
    with pytest.raises(exc.MflibError) as caught:
        raise cls("No file.", fund_house="SBI", url="https://x.test", hint="Try May.")
    assert str(caught.value) == "[SBI] No file. (https://x.test) Hint: Try May."


@pytest.mark.parametrize("cls", ALL)
def test_errors_survive_a_process_pool(cls):
    copy = pickle.loads(pickle.dumps(cls("No file.", fund_house="SBI", hint="Try May.")))
    assert (copy.fund_house, copy.hint, str(copy)) == (
        "SBI",
        "Try May.",
        "[SBI] No file. Hint: Try May.",
    )


def test_bad_input_is_also_a_value_error():
    assert issubclass(exc.UnknownFundHouseError, ValueError)
