"""hwparts CLI. Every command takes --json for machine-readable output."""

from __future__ import annotations

import argparse
import json
import sys
import subprocess
from pathlib import Path

from . import library, refs as res
from .paths import revision
from .selection import ELECTRONICS, FASTENERS, matches, options


def cmd_options(a):
    data = options(a.part, a.size)
    out(a, data, json.dumps(data, indent=2, ensure_ascii=False))
    return 0


def out(args, data, text: str) -> None:
    print(json.dumps(data, indent=1, ensure_ascii=False, default=str) if args.json else text)


def kv(items: list[str]) -> dict[str, str]:
    d = {}
    for it in items or []:
        k, sep, v = it.partition("=")
        if not sep:
            raise SystemExit(f"--param expects k=v, got {it!r}")
        d[k] = v
    return d


def cmd_find(a) -> int:
    q = " ".join(a.query).lower()
    lib = [{"ref": f"library:{e['id']}", "name": e["name"], "format": e["format"], "bbox_mm": e["bbox_mm"],
            "tags": e["tags"], **{k: e[k] for k in library.METADATA if k in e}} for e in library.find(q)]
    parts = []
    if not getattr(a, "library_only", False):
        from . import PARTS
        parts = [{"ref": f"part:{n}", "doc": (f.__doc__ or "").strip().splitlines()[0]}
                 for n, f in PARTS.items() if matches(n, f, q)]
    total = len(lib) + len(parts)
    limit = getattr(a, "limit", None)
    if limit is not None:
        if limit < 1:
            raise ValueError("--limit must be positive")
        lib = lib[:limit]
        parts = parts[:limit - len(lib)]
    rev = revision(library.root())
    data = {"catalog_rev": rev, "library": lib, "parts": parts}
    if limit is not None:
        data["total"] = total
    lines = [f"{x['ref']:40s} {x['format']:5s} {x['bbox_mm']}  {x['name']}" for x in lib]
    lines.extend(f"{x['ref']:40s} generator  {x['doc']}" for x in parts)
    if len(lines) < total:
        lines.append(f"Showing {len(lines)} of {total}")
    out(a, data, "\n".join(lines) or f"no match in catalog {rev}")
    return 0 if lib or parts else 1


def cmd_info(a) -> int:
    kind, _, name = a.ref.partition(":")
    if kind == "part":
        from . import PARTS, core
        data = {"part": name, "doc": PARTS[name].__doc__, "params": core.param_schema(name)}
    else:
        data = {**library.get(name), "catalog_rev": revision(library.owner(name))}
    out(a, data, json.dumps(data, indent=1, ensure_ascii=False))
    return 0


def cmd_make(a) -> int:
    from . import core
    r = core.make(a.part, **kv(a.param))
    if not r.ok:
        out(a, r.spec, "FAILED checks: " + ", ".join(c["name"] for c in r.spec["checks"] if not c["ok"]))
        return 2
    files = core.write(r, Path(a.out), a.stem, tuple(a.format.split(",")))
    out(a, {"files": files, "spec": r.spec}, "\n".join(files.values()))
    return 0


def cmd_resolve(a) -> int:
    p = res.resolve(a.ref, a.format)
    data = {"ref": a.ref, "path": str(p)}
    scheme, name, _ = res.parse(a.ref)
    if scheme == "library":
        data["catalog_rev"] = revision(library.owner(name))
    out(a, data, str(p))
    return 0


def _metadata(a):
    return {k: getattr(a, k) for k in library.METADATA if getattr(a, k) is not None}


def cmd_edit(a) -> int:
    entries = library.edit(a.refs, _metadata(a))
    out(a, entries, "updated " + ", ".join(e["id"] for e in entries))
    return 0


def cmd_bundle(a) -> int:
    from .bundle import bundle
    entries = bundle(a.refs, Path(a.out))
    out(a, {"archive": a.out, "entries": entries}, f"{len(entries)} models -> {a.out}")
    return 0


def cmd_verify_bundle(a) -> int:
    from .bundle import verify
    rows = verify(Path(a.archive))
    out(a, rows, f"{len(rows)} models verified against catalog: {a.archive}")
    return 0


def cmd_check_step(a) -> int:
    from .stepcheck import check_step
    data = check_step(a.file, a.bbox, a.tolerance)
    out(a, data, f"{data['solids']} solids, {data['pairs']} pairs, size {data['size_mm']} mm: ok")
    return 0


def cmd_add(a) -> int:
    e = library.add(Path(a.file), id=a.id, name=a.name, category=a.category, tags=a.tag,
                    source=a.source, license=a.license, **_metadata(a))
    out(a, e, f"added library:{e['id']} {e['bbox_mm']}")
    return 0


def cmd_check(a) -> int:
    """Library integrity (files, sha256, unique ids/hashes) + every part builds with defaults."""
    problems, r = [], library.root()
    cat = library.load()
    for e in cat:
        if "product_url" in e:
            try:
                if library.product_link(e["product_url"]) != e["product_url"]:
                    problems.append(f"{e['id']}: use canonical product_url")
            except ValueError as exc:
                problems.append(f"{e['id']}: {exc}")
        f = r / "library" / e["file"]
        if not f.is_file():
            problems.append(f"{e['id']}: missing {e['file']}")
        elif a.deep and library.sha256(f) != e["sha256"]:
            problems.append(f"{e['id']}: sha256 mismatch")
    for key in ("id", "sha256"):
        seen = [e[key] for e in cat]
        problems += [f"duplicate {key}: {v}" for v in {v for v in seen if seen.count(v) > 1}]
    from . import core
    built = {}
    for n in core.PARTS:
        rr = core.make(n)
        built[n] = rr.ok
        if not rr.ok:
            problems.append(f"part {n}: " + ", ".join(c["name"] for c in rr.spec["checks"] if not c["ok"]))
    data = {"library_entries": len(cat), "parts": built, "problems": problems, "ok": not problems}
    out(a, data, f"library {len(cat)} entries, parts {sum(built.values())}/{len(built)} ok\n" + "\n".join(problems))
    return 0 if not problems else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="hwparts", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help):
        sp = sub.add_parser(name, help=help)
        sp.add_argument("--json", action="store_true")
        sp.set_defaults(fn=fn)
        return sp

    s = add("find", cmd_find, "search library + part generators (all words must match; empty = list all)")
    s.add_argument("query", nargs="*")
    s.add_argument("--library-only", action="store_true", help="skip CAD generators")
    s.add_argument("--limit", type=int, help="cap displayed matches, library first")
    s = add("info", cmd_info, "part parameter schema or library entry: info part:screw | library:<id>")
    s.add_argument("ref")
    s = add("options", cmd_options, "list supported fastener sizes or electronic packages")
    s.add_argument("part", choices=FASTENERS + ELECTRONICS)
    s.add_argument("--size", help="metric size, e.g. M3")
    s = add("make", cmd_make, "generate a part: make screw -p size=M3 -p length=10 --out out/")
    s.add_argument("part", help="generator name from hwparts find")
    s.add_argument("-p", "--param", action="append", default=[], metavar="k=v")
    s.add_argument("--out", default="out")
    s.add_argument("--stem")
    s.add_argument("--format", default="step,stl")
    s = add("resolve", cmd_resolve, "ref -> local file path (library:<id> | part:<name>?k=v)")
    s.add_argument("ref")
    s.add_argument("--format", choices=["step", "stl"])
    s = add("add", cmd_add, "register a model file in library/ (copies it, dedupes by sha256)")
    s.add_argument("file")
    s.add_argument("--category", required=True)
    s.add_argument("--tag", action="append", default=[])
    s.add_argument("--source", required=True)
    s.add_argument("--license", required=True)
    s.add_argument("--id")
    s.add_argument("--name")
    edit = add("edit", cmd_edit, "change metadata on one or more library entries")
    edit.add_argument("refs", nargs="+")
    for parser in (s, edit):
        parser.add_argument("--alias", dest="aliases", action="append", help="repeat to set the alias list")
        parser.add_argument("--product-url", help="public listing URL, empty to clear. Taobao keeps id and skuId")
        for field in library.METADATA:
            if field not in ("aliases", "product_url"):
                parser.add_argument("--" + field)
    s = add("bundle", cmd_bundle, "pack local STEP, GLB, PNG and metadata for library references")
    s.add_argument("refs", nargs="+")
    s.add_argument("--out", required=True, help="destination .zip")
    s = add("verify-bundle", cmd_verify_bundle, "check a ZIP against this catalog without CAD or LFS")
    s.add_argument("archive")
    s = add("check-step", cmd_check_step, "check STEP solids, size and overlaps")
    s.add_argument("file")
    s.add_argument("--bbox", nargs=3, type=float, metavar=("X", "Y", "Z"))
    s.add_argument("--tolerance", type=float, default=0.001, help="size tolerance in mm")
    s = add("check", cmd_check, "validate library catalog and build every part with defaults")
    s.add_argument("--deep", action="store_true", help="re-hash every library file (needs LFS content)")
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except (ValueError, KeyError, RuntimeError, OSError, subprocess.CalledProcessError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
