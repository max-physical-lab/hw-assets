"""Reference-model catalog: library/catalog.json + files under library/."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
from tempfile import NamedTemporaryFile
from urllib.parse import parse_qs, urlencode, urlsplit
from pathlib import Path

from .paths import CACHE, fetch_lfs, materialised, revision, root

FORMATS = {".step": "STEP", ".stp": "STEP", ".stl": "STL", ".3mf": "3MF"}


def catalog_path() -> Path:
    return root() / "library" / "catalog.json"


def _public_load() -> list[dict]:
    return json.loads(catalog_path().read_text(encoding="utf-8"))


def private_root() -> Path:
    return Path(os.environ.get("HW_ASSETS_PRIVATE_DIR", Path.home() / ".local/share/hw-assets-private")).expanduser()


def _private_load() -> list[dict]:
    path = private_root() / "library/catalog.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def load() -> list[dict]:
    public, private = _public_load(), _private_load()
    if repeated := {e["id"] for e in public} & {e["id"] for e in private}:
        raise ValueError(f"duplicate library IDs in public and private catalogs: {', '.join(sorted(repeated))}")
    return public + private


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
    raise KeyError(f"library id not found: {entry_id!r} in catalog {revision(root())} (try `hwparts find`)")


def owner(entry_id: str) -> Path:
    """Root of the catalog an entry belongs to."""
    return private_root() if any(e["id"] == entry_id for e in _private_load()) else root()


def verify(entry: dict, content: bool = True) -> Path:
    """The entry's file in the catalog that owns it, refused unless it is there and, with `content`, is the one
    recorded. Fetches nothing."""
    base = owner(entry["id"])
    file = base / "library" / entry["file"]
    if not file.is_file():
        fault = "is missing"
    elif not content or (actual := sha256(file)) == entry.get("sha256"):
        return file
    elif not materialised(file):
        raise ValueError(f"{file} holds only its Git LFS pointer; "
                         "`git lfs install --local && git lfs pull` in a clone of hw-assets fetches every model")
    else:
        fault = (f"has sha256 {actual}, but its catalog records {entry.get('sha256')} "
                 "(a deliberate change must record the new one)")
    command = shlex.join(["git", "-C", str(base), "checkout", "HEAD", "--", f"library/{entry['file']}"])
    restore = f"restore it with `{command}`" if (base / ".git").exists() else "put the original file back"
    raise ValueError(f"{file} {fault}; {restore}")


def path(entry_id: str) -> Path:
    """Local file of an entry, downloaded if needed and proven to be the one its catalog records."""
    entry = get(entry_id)
    base = owner(entry_id)
    if base != private_root():
        fetch_lfs(base / "library" / entry["file"])
    return verify(entry)


def measure(file: Path) -> dict:
    """bbox (mm) and solid count; STEP and STL via build123d."""
    from build123d import import_step, import_stl

    shape = import_step(str(file)) if FORMATS[file.suffix.lower()] == "STEP" else import_stl(str(file))
    s = shape.bounding_box().size
    return {"bbox_mm": [round(s.X, 3), round(s.Y, 3), round(s.Z, 3)], "solids": len(shape.solids())}


METADATA = ("aliases", "manufacturer", "model", "revision", "description", "fidelity", "limitations", "product_url")


def product_link(url: str) -> str:
    """Keep the exact Taobao item and optional variant without sharing account parameters."""
    if not isinstance(url, str):
        raise ValueError("expected a product URL string")
    parsed = urlsplit(url.strip())
    if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.username is not None:
        raise ValueError("expected a public HTTP(S) product link")
    if parsed.hostname.rstrip(".") != "item.taobao.com":
        return url.strip()
    query = parse_qs(parsed.query, keep_blank_values=True)
    keys = ["id"] + (["skuId"] if "skuId" in query else [])
    for key in keys:
        if len(query.get(key, [])) != 1 or not re.fullmatch(r"[0-9]+", query[key][0]):
            raise ValueError(f"missing or invalid Taobao {key}")
    return "https://item.taobao.com/item.htm?" + urlencode({k: query[k][0] for k in keys})


def _save(entries: list[dict]) -> None:
    target = catalog_path()
    if target.is_relative_to(CACHE):
        raise ValueError("the catalog of an installed hwparts is fixed at its commit; "
                         "set HW_ASSETS_DIR to a clone of hw-assets to change the library")
    data = json.dumps(entries, indent=1, ensure_ascii=False) + "\n"
    with NamedTemporaryFile(dir=target.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(data, encoding="utf-8")
        tmp.chmod(target.stat().st_mode & 0o777 if target.exists() else 0o644)
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)


def edit(refs: list[str], fields: dict) -> list[dict]:
    """Update metadata only, checking all referenced entries before writing."""
    if not fields or fields.keys() - set(METADATA) or not refs:
        raise ValueError("provide references and at least one supported metadata field")
    entries = _public_load()
    by_id = {e["id"]: e for e in entries}
    selected = [by_id[ref.removeprefix("library:")] for ref in dict.fromkeys(refs)]
    changes = fields.copy()
    if changes.get("product_url"):
        changes["product_url"] = product_link(changes["product_url"])
    for entry in selected:
        for key, value in changes.items():
            if value:
                entry[key] = value
            else:
                entry.pop(key, None)
    _save(entries)
    return selected


def add(src: Path, *, id: str | None = None, name: str | None = None, category: str, tags: list[str],
        source: str, license: str, dest_name: str | None = None,
        product_url: str | None = None, **metadata) -> dict:
    """Copy a file into library/<category>/ and register it. Dedupes by sha256."""
    if metadata.keys() - set(METADATA):
        raise ValueError("unsupported metadata field")
    if product_url:
        metadata["product_url"] = product_link(product_url)
    r = root()
    src = Path(src)
    digest = sha256(src)
    cat = _public_load() if catalog_path().exists() else []
    if root().resolve() != private_root().resolve():
        private = _private_load()
        if any(e["id"] == (id or slug(src.stem)) or e["sha256"] == digest for e in private):
            raise ValueError("ID or SHA-256 already exists in private catalog")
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
    entry = {
        "id": entry_id, "name": name or src.stem, "format": fmt,
        "file": str(dest.relative_to(r / "library")), "units": "mm",
        "size_bytes": src.stat().st_size, "sha256": digest, **measured,
        "source": source, "license": license, "tags": sorted(set(tags)),
    }
    entry.update({k: v for k, v in metadata.items() if v})
    cat.append(entry)
    cat.sort(key=lambda e: e["id"])
    with dest.open("xb") as output:
        try:
            with src.open("rb") as source_file:
                shutil.copyfileobj(source_file, output)
            output.flush()
            _save(cat)
        except BaseException:
            dest.unlink(missing_ok=True)
            raise
    return entry
