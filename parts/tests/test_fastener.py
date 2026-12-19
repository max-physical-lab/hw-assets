import json

import pytest

from hwparts import make
from hwparts.fastener import options

SIZES = ["M2", "M3", "M4", "M5"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("alias,head", [("丸頭", "button"), ("杯頭", "socket"), ("扁頭", "pan"), ("沉頭", "countersunk")])
def test_head_selection_and_length(size, alias, head):
    result = make("screw", size=size, head=alias, length=10)
    assert result.ok and result.spec["head"] == head
    expected = 10 if head == "countersunk" else 10 + result.spec["head_height_mm"]
    assert result.spec["bbox_mm"][2] == pytest.approx(expected, abs=.05)
    row = next(v for v in options("screw", size)["variants"] if v["head"] == head)
    assert row["standard"] == result.spec["standard"]
    if size == "M2" and head == "button":
        assert result.spec["standard"] == "approx"
        assert result.spec["bbox_mm"] == pytest.approx([3.8, 3.8, 11.1], abs=.05)


@pytest.mark.parametrize("size", SIZES)
def test_matching_hardware(size):
    assert make("nut", size=size).ok
    assert make("washer", size=size).ok
    assert make("heatset", size=size).ok


def test_small_washer_and_thin_nut():
    washer = make("washer", size="M3", kind="small")
    assert washer.ok and washer.spec["bbox_mm"][:2] == pytest.approx([6, 6], abs=.01)
    thin = make("nut", kind="thin", size="M3")
    assert thin.ok and thin.spec["bbox_mm"][2] == pytest.approx(1.8, abs=.01)


def test_table_selection():
    for family in ("screw", "washer", "nut", "heatset"):
        rows = json.loads(json.dumps(options(family)))["variants"]
        assert rows
        assert options(family, "M3")["variants"] == [
            r for r in rows if r["size"] == ("M3" if family == "washer" else "M3-0.5")
        ]
    pan = next(v for v in options("screw", "M3")["variants"] if v["head"] == "pan")
    assert {6, 8, 10} <= set(pan["lengths_mm"])
    assert 68 not in pan["lengths_mm"]
    voron = make("heatset", size="M3", height=4, catalog_key="M3-0.5-4.0Voron")
    assert voron.ok and voron.spec["catalog_od_mm"] == 5


@pytest.mark.parametrize("length", [0, -1, float("nan"), float("inf")])
def test_invalid_length(length):
    with pytest.raises(ValueError):
        make("screw", length=length)
