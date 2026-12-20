"""Reference-model catalog: library/catalog.json + files under library/."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

from .paths import fetch_lfs, root

FORMATS = {".step": "STEP", ".stp": "STEP", ".stl": "STL", ".3mf": "3MF"}


def catalog_path() -> Path:
    return root() / "library" / "catalog.json"


def load() -> list[dict]:
    return json.loads(catalog_path().read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def find(query: str = "", tags: list[str] | None = None) -> list[dict]:
    """All words in `query` must appear in id/name/tags/source and optional identity fields (case-insensitive)."""
    words = query.lower().split()
    out = []
    for e in load():
        hay = " ".join([e["id"], e["name"], e["source"], *e["tags"], *e.get("aliases", []), e.get("description", ""), e.get("manufacturer", ""), e.get("model", ""), e.get("revision", ""), e.get("product_url", "")]).lower()
        if all(w in hay for w in words) and all(t in e["tags"] for t in tags or []):
            out.append(e)
    return out


def get(entry_id: str) -> dict:
    for e in load():
        if e["id"] == entry_id:
            return e
    raise KeyError(f"library id not found: {entry_id!r} (try `hwparts find`)")


def path(entry_id: str) -> Path:
    return fetch_lfs(root() / "library" / get(entry_id)["file"])


def measure(file: Path) -> dict:
    """bbox (mm) and solid count; STEP and STL via build123d."""
    from build123d import import_step, import_stl

    shape = import_step(str(file)) if FORMATS[file.suffix.lower()] == "STEP" else import_stl(str(file))
    s = shape.bounding_box().size
    return {"bbox_mm": [round(s.X, 3), round(s.Y, 3), round(s.Z, 3)], "solids": len(shape.solids())}


def add(src: Path, *, id: str | None = None, name: str | None = None, category: str, tags: list[str],
        source: str, license: str, dest_name: str | None = None,
        product_url: str | None = None) -> dict:
    """Copy a file into library/<category>/ and register it. Dedupes by sha256."""
    r = root()
    src = Path(src)
    digest = sha256(src)
    cat = load() if catalog_path().exists() else []
    for e in cat:
        if e["sha256"] == digest:
            raise ValueError(f"duplicate of existing entry {e['id']!r}")
    fmt = FORMATS[src.suffix.lower()]
    dest = r / "library" / category / (dest_name or src.name)
    entry_id = id or slug(src.stem)
    if any(e["id"] == entry_id for e in cat):
        raise ValueError(f"id already used: {entry_id!r}")
    if dest.exists():
        raise ValueError(f"destination already exists: {dest}")
    measured = measure(src)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    entry = {
        "id": entry_id, "name": name or src.stem, "format": fmt,
        "file": str(dest.relative_to(r / "library")), "units": "mm",
        "size_bytes": dest.stat().st_size, "sha256": digest, **measured,
        "source": source, "license": license, "tags": sorted(set(tags)),
    }
    if product_url:
        entry["product_url"] = product_url
    cat.append(entry)
    cat.sort(key=lambda e: e["id"])
    catalog_path().write_text(json.dumps(cat, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return entry
