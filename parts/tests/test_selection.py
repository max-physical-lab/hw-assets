import json

import pytest

from hwparts import core, refs
from hwparts.cli import main


@pytest.mark.parametrize("query,name", [
    ("M3杯頭螺絲", "screw"), ("沉頭 M4", "screw"), ("熱熔螺母 M3", "heatset"),
    ("墊片 M5", "washer"), ("M3 螺帽", "nut"), ("0603 電阻", "resistor"),
    ("電容 0805", "capacitor"), ("IC LQFP100", "ic"),
])
def test_find_generator(query, name, capsys):
    assert main(["find", query, "--json"]) == 0
    found = json.loads(capsys.readouterr().out)
    assert "part:" + name in {entry["ref"] for entry in found["parts"]}


def test_cli_options(capsys):
    assert main(["options", "screw", "--size", "M3", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)["variants"]
    assert rows and all(v["size"].split("-")[0] == "M3" for v in rows)
    assert any(v["head"] == "socket" and 10 in v["lengths_mm"] for v in rows)
    assert main(["options", "ic", "--json"]) == 0
    assert "LQFP100" in json.loads(capsys.readouterr().out)["packages"]


def test_identical_requests_reuse_step(tmp_path, monkeypatch):
    monkeypatch.setattr(refs, "CACHE", tmp_path)
    screw = refs.resolve("part:screw?size=M3&head=杯頭&length=10")
    resistor = refs.resolve("part:resistor?package=0603")
    assert screw.is_file() and resistor.is_file() and screw != resistor
    def no_rebuild(*args, **kwargs):
        raise AssertionError("unexpected rebuild")
    monkeypatch.setattr(core, "make", no_rebuild)
    assert refs.resolve("part:screw?head=socket") == screw
    assert refs.resolve("part:resistor") == resistor


def test_find_limit_preserves_total_and_default(capsys):
    assert main(["find", "--json"]) == 0
    all_matches = json.loads(capsys.readouterr().out)
    assert set(all_matches) == {"catalog_rev", "library", "parts"}
    n = len(all_matches["library"])
    assert main(["find", "--limit", str(n + 1), "--json"]) == 0
    limited = json.loads(capsys.readouterr().out)
    assert limited["total"] == n + len(all_matches["parts"])
    assert limited["parts"] == all_matches["parts"][:1]
    assert main(["find", "--limit", "0"]) == 2
