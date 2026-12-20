import json

import pytest
from build123d import Box, Compound, Pos, export_step

from hwparts.cli import main


@pytest.fixture
def step_file(tmp_path):
    def create(offset):
        path = tmp_path / "assembly.step"
        export_step(Compound(children=[Box(10, 10, 10), Pos(offset, 0, 0) * Box(10, 10, 10)]), path)
        return str(path)
    return create


def test_separate_and_touching(step_file, capsys):
    for offset in (10, 12):
        assert main(["check-step", step_file(offset), "--bbox", str(offset + 10), "10", "10", "--json"]) == 0
        data = json.loads(capsys.readouterr().out)
        assert data["solids"] == 2
        assert data["pairs"] == 1


def test_overlap(step_file, capsys):
    assert main(["check-step", step_file(9)]) != 0
    assert "overlap" in capsys.readouterr().err


def test_containment(tmp_path, capsys):
    path = tmp_path / "contained.step"
    export_step(Compound(children=[Box(10, 10, 10), Box(2, 2, 2)]), path)
    assert main(["check-step", str(path)]) != 0
    assert "overlap" in capsys.readouterr().err


def test_missing_file(tmp_path, capsys):
    assert main(["check-step", str(tmp_path / "missing.step")]) != 0
    assert "not found" in capsys.readouterr().err


def test_size_mismatch(step_file, capsys):
    assert main(["check-step", step_file(12), "--bbox", "20", "10", "10"]) != 0
    assert "differs" in capsys.readouterr().err


def test_invalid_tolerance(step_file, capsys):
    assert main(["check-step", step_file(12), "--tolerance", "-1"]) != 0
    assert "tolerance" in capsys.readouterr().err
