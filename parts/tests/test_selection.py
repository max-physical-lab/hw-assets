import json
import os
import subprocess
import sys
from pathlib import Path

import build123d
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


def complete(file):
    data = Path(file).read_bytes()
    if Path(file).suffix == ".stl":
        return len(data) == 84 + 50 * int.from_bytes(data[80:84], "little")
    return data.rstrip().endswith(b"END-ISO-10303-21;")


exports = pytest.mark.parametrize("ref,exporter", [
    ("part:washer", "export_step"), ("part:washer?_fmt=stl", "export_stl"),
    ("library:bearing-608zz-vendor?_fmt=stl", "export_stl")])


def halfway(monkeypatch, exporter, then):
    """Let the export write half of its file, then call `then`, then finish."""
    export = getattr(build123d, exporter)

    def halting(shape, file):
        export(shape, file)
        whole = Path(file).read_bytes()
        Path(file).write_bytes(whole[:len(whole) // 2])
        then()
        Path(file).write_bytes(whole)
        return True

    for module in (build123d, core):
        monkeypatch.setattr(module, exporter, halting)


@exports
def test_interrupted_export_is_not_served(ref, exporter, tmp_path, monkeypatch):
    def interrupt():
        raise KeyboardInterrupt

    monkeypatch.setattr(refs, "CACHE", tmp_path)
    with monkeypatch.context() as patch:
        halfway(patch, exporter, interrupt)
        with pytest.raises(KeyboardInterrupt):
            refs.resolve(ref)
    assert complete(refs.resolve(ref))


@exports
def test_two_processes_building_one_file_both_get_it_whole(ref, exporter, tmp_path, monkeypatch):
    served = []

    def other_process():
        run = subprocess.run([sys.executable, "-m", "hwparts.cli", "resolve", ref], capture_output=True, text=True,
                             check=True, env={**os.environ, "HW_ASSETS_CACHE": str(tmp_path)})
        served.append((run.stdout.strip(), complete(run.stdout.strip())))

    monkeypatch.setattr(refs, "CACHE", tmp_path)
    halfway(monkeypatch, exporter, other_process)
    mine = refs.resolve(ref)
    assert served == [(str(mine), True)] and complete(mine)
    assert not [p for p in tmp_path.rglob("*") if p.name.startswith("tmp")]


def test_export_that_reports_failure_is_not_served(tmp_path, monkeypatch):
    def failing(shape, file):
        Path(file).write_bytes(b"part of a mesh")
        return False

    monkeypatch.setattr(refs, "CACHE", tmp_path)
    monkeypatch.setattr(core, "export_stl", failing)
    for ref in ("part:washer?_fmt=stl", "library:bearing-608zz-vendor?_fmt=stl"):
        with pytest.raises(RuntimeError, match="could not be written"):
            refs.resolve(ref)
    assert not list(tmp_path.rglob("*.stl"))
