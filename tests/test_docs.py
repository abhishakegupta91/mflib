import re
from pathlib import Path

import pytest

import mflib

ROOT = Path(__file__).parent.parent
USAGE = (ROOT / "docs/USAGE.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("amc", mflib.list_amcs(), ids=lambda a: a.code)
def test_every_fund_house_has_a_usage_section(amc):
    section = USAGE.split(f"\n## {amc.code}\n")[1].split("\n## ")[0]
    kind = "automatic" if amc.automatic else "manual"
    assert f"{amc.name} · {kind} · [page]({amc.page})" in section
    assert ("get_portfolios" if amc.automatic else "read_file") in section
    assert f"`{amc.code}`" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_every_example_is_valid_python_and_uses_real_names():
    examples = re.findall(r"```python\n(.*?)```", USAGE, re.S)
    assert len(examples) > 10
    for code in examples:
        compile(code, "USAGE.md", "exec")
        for name in re.findall(r"mflib\.(\w+)", code):
            assert hasattr(mflib, name), name
