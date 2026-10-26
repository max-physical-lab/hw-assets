import json
import subprocess
import sys

import pytest

from hwparts import library, refs as resolve
from hwparts.paths import root


def test_catalog_integrity():
    cat = library.load()
    assert len(cat) > 50
    assert len({e["id"] for e in cat}) == len(cat) and len({e["sha256"] for e in cat}) == len(cat)
    for e in cat:
        assert (root() / "library" / e["file"]).is_file(), e["id"]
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


def test_cli_find_json():
    out = subprocess.run([sys.executable, "-m", "hwparts.cli", "find", "--json", "bearing"], capture_output=True,
                         text=True, check=True).stdout
    d = json.loads(out)
    assert any(p["ref"] == "part:bearing" for p in d["parts"])
