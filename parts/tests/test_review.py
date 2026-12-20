"""Exercise the real review entry point with small stand-ins for CAD and jobdesk."""

import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest


@pytest.fixture
def review(tmp_path):
    root = Path(__file__).resolve().parents[2]
    src = tmp_path / "design/reference-models"
    model = src / "ms-1000"
    model.mkdir(parents=True)
    for name in ("review.py", "review.toml", "board-views.sh"):
        shutil.copy(root / "design/reference-models" / name, src)
    shutil.copy(root / "review", tmp_path)
    (src / "psu_common.py").touch()
    (model / "Makefile").touch()
    (model / "spec.py").touch()
    (model / "snapshots.sh").write_text(
        "echo views >> calls\n"
        "for view in preview section terminals guard face bottom; do\n"
        " printf '\\211PNG\\r\\n\\032\\nimage' > \"$view.png\"\ndone\n"
    )
    report = dict(
        status="ok",
        parts={"case": {"solid_count": 2}},
        selection=None,
        assertions=[{"passed": True}],
        warnings=[],
        interferences=[],
        skipped_counts={},
    )
    (model / "fixture.json").write_text(json.dumps(report))

    def executable(name, body):
        file = tmp_path / name
        file.write_text("#!/bin/sh\nset -e\n" + body)
        file.chmod(0o755)
        return file

    lab = executable(
        "lab",
        "echo cad >> calls\ncp fixture.json out/mechanism.json\n"
        "echo model > out/ms-1000.step\necho strip > out/strip.step\n",
    )
    executable("magick", 'for last; do :; done\ncp preview.png "$last"\n')
    executable(
        "jobdesk",
        "stage=${1#review-}; shift\n"
        'exec uv run --no-project --python 3.13 python design/reference-models/review.py --stage "$stage" "$@"\n',
    )

    def invoke(*args, ok=True):
        result = subprocess.run(
            [tmp_path / "review", *args, "ms-1000"],
            cwd=tmp_path,
            env={
                **os.environ,
                "LAB": str(lab),
                "PATH": f"{tmp_path}:{os.environ['PATH']}",
            },
            capture_output=True,
            text=True,
        )
        assert (result.returncode == 0) == ok, result
        return result.stdout + result.stderr

    return model, invoke


def test_review_dependencies(review):
    model, run = review
    assert "cad" in run("--plan")
    run()
    assert "reused" in run()
    (model / "section.png").unlink()
    run()
    (model / "snapshots.sh").open("a").write("# angle\n")
    run()
    (model.parent / "psu_common.py").write_text("pitch=10")
    run()
    (model / "out/strip.step").write_text("replaced")
    run()
    run("--fresh")
    assert (model / "calls").read_text().split() == [
        "cad",
        "views",
        "views",
        "views",
    ] + ["cad", "views"] * 3


def test_failed_snapshot_resumes_and_never_reuses_missing_images(review):
    model, run = review
    run()
    script = model / "snapshots.sh"
    original = script.read_text()
    script.write_text("exit 0\n")
    assert "stale" in run(ok=False)
    assert not (model / "out/review.png").exists()
    script.write_text(original)
    run()
    assert (model / "calls").read_text().split() == ["cad", "views", "views"]


@pytest.mark.parametrize(
    "bad",
    [
        dict(selection="one"),
        dict(skipped_counts={"absent_part": 1}),
        dict(warnings=["partial"]),
        dict(interferences=["overlap"]),
        dict(assertions=[{"passed": False}]),
        dict(status="failed"),
    ],
)
def test_partial_cad_cannot_promote(review, bad):
    model, run = review
    report = model / "fixture.json"
    report.write_text(json.dumps(json.loads(report.read_text()) | bad))
    assert "failed CAD" in run(ok=False)
    assert not (model / "out/review.json").exists()


def test_missing_cad_products(review):
    model, run = review
    run()
    (model.parents[2] / "lab").write_text("#!/bin/sh\nexit 0\n")
    assert "stale" in run(ok=False)
    assert not (model / "out/review.png").exists()
