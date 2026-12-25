import json
import shutil
import subprocess
import sys
from hashlib import sha256

import pytest

from hwparts import library, refs as resolve
from hwparts.paths import root


def test_catalog_integrity():
    cat = library.load()
    assert len(cat) > 50
    assert len({e["id"] for e in cat}) == len(cat) and len({e["sha256"] for e in cat}) == len(cat)
    for e in cat:
        assert library.path(e["id"]).is_file(), e["id"]
        assert e["license"] and e["source"] and e["units"] == "mm" and len(e["sha256"]) == 64


def test_catalog_sha_matches_files_sample():
    for eid in ("bearing-608zz-vendor", "pantilt-pan-mount", "motor-nema17-17hd40"):
        e = library.get(eid)
        assert library.sha256(library.path(eid)) == e["sha256"]


def test_find_and_unknown_id():
    assert any(e["id"] == "rpi4-model-b" for e in library.find("raspberry pi"))
    with pytest.raises(KeyError):
        library.get("nope")


def test_vendor_608_agrees_with_generated():
    from hwparts import make
    v, g = library.get("bearing-608zz-vendor")["bbox_mm"], make("bearing", designation="608zz").spec["bbox_mm"]
    assert sorted(v) == pytest.approx(sorted(g), abs=0.05)


def test_resolve_library_and_part(tmp_path, monkeypatch):
    monkeypatch.setattr(resolve, "CACHE", tmp_path)
    assert resolve.resolve("library:bearing-608zz-vendor").suffix == ".step"
    p = resolve.resolve("part:screw?size=M3&length=6&_fmt=stl")
    assert p.suffix == ".stl" and p.stat().st_size > 100
    assert resolve.resolve("part:screw?length=6&size=M3&_fmt=stl") == p  # cache key independent of order
    stl = resolve.resolve("library:bearing-608zz-vendor?_fmt=stl")
    assert stl.suffix == ".stl" and stl.stat().st_size > 1000
    with pytest.raises(ValueError):
        resolve.resolve("foo:bar")


@pytest.mark.parametrize("ref, offered", [
    ("part:washer?_fmt=obj", "step, stl"),
    ("library:bearing-608zz-vendor?_fmt=obj", "step, stl"),
    ("library:nikon-p900-body?_fmt=step", "stl"),
])
def test_format_that_cannot_be_delivered_is_refused_before_anything_is_built(ref, offered, tmp_path, monkeypatch):
    monkeypatch.setattr(resolve, "CACHE", tmp_path / "cache")
    with pytest.raises(ValueError, match=f"available: {offered}$"):
        resolve.resolve(ref)
    assert not (tmp_path / "cache").exists()


def test_make_writes_nothing_when_one_format_is_unknown(tmp_path):
    from hwparts import core

    with pytest.raises(ValueError, match="cannot write obj; available: step, stl"):
        core.write(core.make("washer"), tmp_path / "out", formats=("step", "obj"))
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("fmt", ["stl", "step"])
def test_export_cut_short_is_refused_and_leaves_nothing(fmt, tmp_path, monkeypatch):
    from build123d import Box
    from hwparts import core

    real = getattr(core, f"export_{fmt}")

    def disk_fills(shape, path):
        assert real(shape, path)
        with open(path, "r+b") as stream:
            stream.truncate(stream.seek(0, 2) - 40)
        return True  # as OCCT does when only its last write fails

    monkeypatch.setattr(core, f"export_{fmt}", disk_fills)
    with pytest.raises(RuntimeError, match=f"box.{fmt} could not be written whole"):
        core.export(Box(1, 1, 1), tmp_path / f"box.{fmt}", fmt)
    assert not list(tmp_path.iterdir())


def test_cli_find_json():
    out = subprocess.run([sys.executable, "-m", "hwparts.cli", "find", "--json", "bearing"], capture_output=True,
                         text=True, check=True).stdout
    d = json.loads(out)
    assert any(p["ref"] == "part:bearing" for p in d["parts"])


def test_optional_identity_metadata_is_searchable_and_returned(monkeypatch, capsys):
    from argparse import Namespace
    from hwparts.cli import cmd_find
    entry = {"id": "board-ref", "name": "Development board", "source": "drawing",
             "tags": ["pcb"], "format": "STEP", "bbox_mm": [66, 41, 1.6],
             "aliases": ["STM32 G474"], "revision": "unconfirmed",
             "fidelity": "approximate", "limitations": "board revision unknown"}
    monkeypatch.setattr(library, "load", lambda: [entry])
    assert library.find("stm32 g474") == [entry]
    assert library.find("unconfirmed") == [entry]
    assert cmd_find(Namespace(query=["g474"], json=True)) == 0
    found = json.loads(capsys.readouterr().out)["library"][0]
    assert found["fidelity"] == "approximate"
    assert found["limitations"] == "board revision unknown"


def test_add_rejects_collisions_without_modifying_files(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "root", lambda: tmp_path)
    cat = tmp_path / "library" / "catalog.json"
    cat.parent.mkdir()
    src = tmp_path / "new.step"
    src.write_text("new content")
    existing = cat.parent / "boards" / src.name
    existing.parent.mkdir()
    existing.write_text("existing content")
    cat.write_text(json.dumps([{"id": "taken", "sha256": "0" * 64}]))
    kwargs = dict(category="boards", tags=[], source="source", license="license")
    before = cat.read_text()
    with pytest.raises(ValueError, match="id already used"):
        library.add(src, id="taken", **kwargs)
    with pytest.raises(ValueError, match="destination already exists"):
        library.add(src, id="fresh", **kwargs)
    assert existing.read_text() == "existing content"
    assert cat.read_text() == before


def test_product_url_round_trip(tmp_path, monkeypatch, capsys):
    from hwparts.cli import main

    monkeypatch.setattr(library, "root", lambda: tmp_path)
    monkeypatch.setattr(library, "measure", lambda _: {"bbox_mm": [1, 2, 3], "solids": 1})
    src = tmp_path / "board.step"
    src.write_text("test model")
    url = "https://example.org/item?id=123&skuId=456"
    monkeypatch.setattr(sys, "argv", ["hwparts", "add", str(src), "--category", "electronics",
                                    "--source", "photo", "--license", "test", "--product-url", url])
    assert main() == 0
    capsys.readouterr()
    assert library.get("board")["source"] == "photo"
    monkeypatch.setattr(sys, "argv", ["hwparts", "find", "456", "--json"])
    assert main() == 0
    assert json.loads(capsys.readouterr().out)["library"][0]["product_url"] == url


def test_catalog_commands_skip_cad_in_clean_process():
    code = """
import sys
from hwparts.cli import main
assert main(["find", "header", "--library-only", "--limit", "3", "--json"]) == 0
assert main(["info", "library:can-vp230-approx"]) == 0
assert main(["resolve", "library:can-vp230-approx"]) == 0
assert not {"build123d", "OCP", "bd_warehouse", "py_gearworks"}.intersection(sys.modules)
"""
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    data, _ = json.JSONDecoder().raw_decode(result.stdout)
    assert len(data["library"]) == 3 < data["total"]
    assert not data["parts"]


def test_generator_options_first():
    code = """
from hwparts import options
assert options("screw", "M3")["variants"]
from hwparts import PARTS
assert {"screw", "standoff", "bearing", "gear_pair", "ic"} <= PARTS.keys()
"""
    subprocess.run([sys.executable, "-c", code], check=True)


@pytest.fixture
def two_catalogs(tmp_path, monkeypatch):
    public, private = tmp_path / "public", tmp_path / "private"
    for base, key in ((public, "public-part"), (private, "private-part")):
        directory = base / "library"
        directory.mkdir(parents=True)
        (directory / f"{key}.step").write_text(key)
        (directory / "catalog.json").write_text(json.dumps([
            {"id": key, "name": key, "file": f"{key}.step", "source": "test", "tags": [],
             "sha256": sha256(key.encode()).hexdigest()}
        ]))
    monkeypatch.setattr(library, "root", lambda: public)
    monkeypatch.setenv("HW_ASSETS_PRIVATE_DIR", str(private))
    return public, private


def test_private_catalog_is_read_without_changing_public_catalog(two_catalogs):
    public, private = two_catalogs
    assert [e["id"] for e in library.find("part")] == ["public-part", "private-part"]
    assert library.path("public-part").read_text() == "public-part"
    assert library.path("private-part").read_text() == "private-part"
    (private / "library/catalog.json").write_text((public / "library/catalog.json").read_text())
    with pytest.raises(ValueError, match="duplicate library IDs"):
        library.load()


def test_check_looks_in_the_catalog_that_owns_each_entry(two_catalogs, monkeypatch, capsys):
    from hwparts import core
    from hwparts.cli import main

    def check(*args):
        code = main(["check", "--json", *args])
        captured = capsys.readouterr()
        return code, json.loads(captured.out)["problems"] if captured.out else captured.err

    monkeypatch.setattr(core, "PARTS", {})
    public, private = two_catalogs
    assert check() == check("--deep") == (0, [])
    models = public / "library/public-part.step", private / "library/private-part.step"
    for model in models:
        model.write_text("changed")
    assert check() == (0, [])
    code, problems = check("--deep")
    assert code == 1 and [p.split(" ")[:2] for p in problems] == [[f"{m.stem}:", str(m)] for m in models]
    models[0].write_text("version https://git-lfs.github.com/spec/v1")
    models[1].unlink()
    assert check()[1] == [p for p in check("--deep")[1] if "private-part" in p]
    pointer, missing = check("--deep")[1]
    assert "Git LFS pointer" in pointer and "is missing" in missing
    (private / "library/catalog.json").write_text((public / "library/catalog.json").read_text())
    code, error = check()
    assert code == 2 and "duplicate library IDs" in error and "public-part" in error


@pytest.mark.parametrize("query", ["", "?_fmt=stl"])
def test_changed_model_is_neither_returned_nor_converted(query, tmp_path, monkeypatch):
    source = library.path("bearing-608zz-vendor")
    monkeypatch.setattr(library, "root", lambda: tmp_path)
    monkeypatch.setattr(resolve, "CACHE", tmp_path / "cache")
    monkeypatch.setenv("HW_ASSETS_PRIVATE_DIR", str(tmp_path / "private"))
    (tmp_path / "library").mkdir()
    model = tmp_path / "library/model.step"
    model.write_bytes(source.read_bytes() + b"\n")
    (tmp_path / "library/catalog.json").write_text(json.dumps(
        [{"id": "model", "file": model.name, "format": "STEP", "sha256": library.sha256(source)}]))
    with pytest.raises(ValueError, match="put the original file back"):
        resolve.resolve("library:model" + query)
    assert not (tmp_path / "cache").exists()
    shutil.copy(source, model)
    assert resolve.resolve("library:model" + query).is_file()
