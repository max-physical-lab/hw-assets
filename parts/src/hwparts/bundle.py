"""Local delivery ZIP from exact catalogued STEP files. No CAD regeneration."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

from . import library


def _convert(step: Path, glb: Path, png: Path) -> None:
    for args in (["export", step, glb], ["snapshot", step, png, "--camera=-23:52", "--display", "shaded"]):
        subprocess.run(["cadgen", *args], check=True, stdout=subprocess.DEVNULL)
    for path, magic in ((glb, b"glTF"), (png, b"\x89PNG\r\n\x1a\n")):
        with path.open("rb") as stream:
            if stream.read(len(magic)) != magic:
                raise ValueError(f"invalid preview: {path.name}")


def verify(archive: Path, expected: list[dict] | None = None) -> list[dict]:
    """Check the staged ZIP or a transferred kit against catalog metadata, without LFS."""
    try:
        with ZipFile(archive) as z:
            names = z.namelist()
            if len(set(names)) != len(names):
                raise ValueError("duplicate ZIP member")
            entries = json.loads(z.read("catalog.json"))
            if not isinstance(entries, list) or not entries or (expected is not None and entries != expected):
                raise ValueError("incorrect bundle manifest")
            catalog = {e["id"]: e for e in library.load()}
            required = {"catalog.json"}
            for row in entries:
                if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                    raise ValueError("invalid bundle entry")
                key = row["id"]
                if key not in catalog or f"{key}.step" in required:
                    raise ValueError(f"unknown or repeated entry: {key}")
                reference = catalog[key]
                files = dict(file=f"{key}.step", glb=f"{key}.glb", preview=f"{key}.png")
                if reference["format"] != "STEP" or row != reference | files:
                    raise ValueError(f"{key}: catalog metadata changed")
                required.update(files.values())
                if "KiCad exception" in row["license"]:
                    required.add("KiCad-packages3D-LICENSE.md")
                with z.open(files["file"]) as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != reference["sha256"]:
                        raise ValueError(f"{key}: STEP mismatch")
                for field, magic in (("glb", b"glTF"), ("preview", b"\x89PNG\r\n\x1a\n")):
                    with z.open(files[field]) as stream:
                        if stream.read(len(magic)) != magic:
                            raise ValueError(f"{key}: invalid {field}")
                        while stream.read(1 << 20):  # read through EOF for CRC verification
                            pass
            if set(names) != required:
                raise ValueError("unexpected or missing bundle files")
            if "KiCad-packages3D-LICENSE.md" in required:
                license_path = library.root() / "library/licenses/KiCad-packages3D-LICENSE.md"
                if z.read(license_path.name) != license_path.read_bytes():
                    raise ValueError("KiCad license mismatch")
            return entries
    except (BadZipFile, KeyError, UnicodeDecodeError) as exc:
        raise ValueError(f"invalid ZIP: {exc}") from exc


def bundle(refs: list[str], dest: Path) -> list[dict]:
    """Stage beside the destination so a failed export cannot replace a good bundle."""
    if dest.suffix.lower() != ".zip" or not refs:
        raise ValueError("supply library references and an output .zip")
    ids = list(dict.fromkeys(ref.removeprefix("library:") for ref in refs))
    entries = [library.get(key) for key in ids]
    for entry in entries:
        key = entry["id"]
        if entry["format"] != "STEP" or not key or Path(key).name != key or key == "..":
            raise ValueError(f"expected a STEP library entry: {key}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as folder:
        tmp = Path(folder)
        archive = tmp / "bundle.zip"
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
            for entry in entries:
                key = entry["id"]
                step = tmp / f"{key}.step"
                shutil.copyfile(library.path(key), step)
                if library.sha256(step) != entry["sha256"]:
                    raise ValueError(f"{key}: sha256 mismatch")
                glb, png = step.with_suffix(".glb"), step.with_suffix(".png")
                _convert(step, glb, png)
                for file in (step, glb, png):
                    z.write(file, file.name)
                entry["file"] = step.name
                entry["glb"] = glb.name
                entry["preview"] = png.name
            if any("KiCad exception" in e["license"] for e in entries):
                license_file = library.root() / "library/licenses/KiCad-packages3D-LICENSE.md"
                z.write(license_file, license_file.name)
            z.writestr("catalog.json", json.dumps(entries, indent=2, ensure_ascii=False) + "\n")
        verify(archive, entries)
        archive.replace(dest)
    return entries
