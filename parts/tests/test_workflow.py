import json
from zipfile import ZipFile

import pytest

from hwparts import bundle, library
from hwparts.cli import main


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "root", lambda: tmp_path)
    monkeypatch.setenv("HW_ASSETS_PRIVATE_DIR", str(tmp_path / "private"))
    monkeypatch.setattr(library, "measure", lambda _: {"bbox_mm": [1, 2, 3], "solids": 1})
    for key in ("open", "closed"):
        src = tmp_path / f"{key}.step"
        src.write_text(key)
        assert main(["add", str(src), "--category", "parts", "--source", "photo",
                     "--license", "example", "--alias", "alias", "--model", "M",
                     "--revision", "v1", "--fidelity", "approximate",
                     "--limitations", "holes estimated"]) == 0
    return library.catalog_path()


def test_metadata(catalog):
    assert len(library.find("alias M v1")) == 2
    refs = ["library:open", "library:closed"]
    url = "https://item.taobao.com/item.htm?mi_id=private&skuId=123&id=456&spm=test"
    assert main(["edit", *refs, "--product-url", url]) == 0
    assert len(library.find("123")) == 2
    for row in library.load():
        assert row["product_url"] == "https://item.taobao.com/item.htm?id=456&skuId=123"
        assert row["limitations"] == "holes estimated"
        assert row["source"] == "photo"
    assert main(["edit", "open", "--product-url", ""]) == 0
    assert "product_url" not in library.get("open")
    assert "product_url" in library.get("closed")


@pytest.mark.parametrize("args", [
    ["open", "unknown", "--model", "new"],
    ["open", "--product-url", "https://item.taobao.com/item.htm?id=1&skuId="],
    ["open", "--product-url", "https://item.taobao.com/item.htm?id=1&id=2"],
    ["open", "--product-url", "file:///private"],
    ["open"],
])
def test_reject_edit_without_partial_changes(catalog, args):
    before = catalog.read_bytes()
    assert main(["edit", *args]) == 2
    assert catalog.read_bytes() == before


def test_failed_save_cleans_up_model(catalog, monkeypatch, tmp_path):
    def fail(_):
        raise OSError("write failed")

    monkeypatch.setattr(library, "_save", fail)
    src = tmp_path / "new.step"
    src.write_text("new")
    with pytest.raises(OSError):
        library.add(src, category="parts", tags=[], source="drawing", license="test")
    assert not (catalog.parent / "parts" / src.name).exists()


def test_bundle_integrity(catalog, tmp_path, monkeypatch):
    def convert(step, glb, png):
        glb.write_bytes(b"glTFpreview")
        png.write_bytes(b"\x89PNG\r\n\x1a\nimage")

    monkeypatch.setattr(bundle, "_convert", convert)
    zip_path = tmp_path / "kit.zip"
    before = catalog.read_bytes()
    args = ["bundle", "open", "library:open", "closed", "--out", str(zip_path)]
    assert main(args) == 0
    assert catalog.read_bytes() == before
    with ZipFile(zip_path) as kit:
        entries = json.loads(kit.read("catalog.json"))
        assert len(entries) == 2
        for entry in entries:
            assert kit.read(entry["file"]).decode() == entry["id"]
            assert kit.read(entry["glb"]) == b"glTFpreview"
            assert kit.read(entry["preview"]) == b"\x89PNG\r\n\x1a\nimage"
    original = zip_path.read_bytes()
    library.path("closed").write_bytes(b"different")
    assert main(args) == 2
    assert zip_path.read_bytes() == original


def test_interrupted_conversion_keeps_previous_delivery(catalog, tmp_path, monkeypatch):
    def fail(step, glb, png):
        glb.write_bytes(b"partial")
        raise OSError("snapshot failed")

    monkeypatch.setattr(bundle, "_convert", fail)
    output = tmp_path / "kit.zip"
    output.write_bytes(b"previous delivery")
    assert main(["bundle", "open", "--out", str(output)]) == 2
    assert output.read_bytes() == b"previous delivery"


def test_check_flags_tracking_parameters(catalog, monkeypatch, capsys):
    from hwparts import core

    monkeypatch.setattr(core, "PARTS", {})
    entries = library.load()
    entries[0]["product_url"] = "https://item.taobao.com/item.htm?id=42&mi_id=private"
    catalog.write_text(json.dumps(entries))
    capsys.readouterr()
    assert main(["check", "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["problems"] == ["closed: use canonical product_url"]


def test_review_failure_hides_old_sheet_and_keeps_full_log(tmp_path):
    import os
    import subprocess
    from pathlib import Path

    review = Path(__file__).resolve().parents[2] / "design/reference-models/review.sh"
    out = tmp_path / "out"
    out.mkdir()
    (out / "review.png").write_bytes(b"previous")
    (tmp_path / "snapshots.sh").write_text("exit 0\n")
    lab = tmp_path / "lab"
    lab.write_text("#!/bin/sh\necho first-message\ni=0\nwhile [ $i -lt 20 ]; do echo detail; i=$((i+1)); done\necho final-error\nexit 1\n")
    lab.chmod(0o755)
    run = subprocess.run([review, tmp_path], env={**os.environ, "LAB": str(lab)},
                         capture_output=True, text=True)
    assert run.returncode != 0 and not (out / "review.png").exists()
    assert "first-message" in (out / "review.log").read_text()
    assert "first-message" not in run.stderr and "final-error" in run.stderr


def test_verify_bundle_without_lfs(catalog, tmp_path, monkeypatch):
    def convert(step, glb, png):
        glb.write_bytes(b"glTFpreview")
        png.write_bytes(b"\x89PNG\r\n\x1a\nimage")

    monkeypatch.setattr(bundle, "_convert", convert)
    target = tmp_path / "kit.zip"
    bundle.bundle(["open"], target)
    library.path("open").unlink()
    assert main(["verify-bundle", str(target)]) == 0
    with ZipFile(target) as z:
        data = {name: z.read(name) for name in z.namelist()}
    for member in ("open.step", "open.glb", "open.png", "catalog.json"):
        with ZipFile(target, "w") as z:
            for name, content in data.items():
                z.writestr(name, b"corrupt" if name == member else content)
        assert main(["verify-bundle", str(target)]) == 2


def test_bad_archive_never_replaces_delivery(catalog, tmp_path, monkeypatch):
    def convert(step, glb, png):
        glb.write_bytes(b"glTFpreview")
        png.write_bytes(b"wrong")

    monkeypatch.setattr(bundle, "_convert", convert)
    target = tmp_path / "kit.zip"
    target.write_bytes(b"previous")
    assert main(["bundle", "open", "--out", str(target)]) == 2
    assert target.read_bytes() == b"previous"
