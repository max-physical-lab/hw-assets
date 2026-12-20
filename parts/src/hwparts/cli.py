"""hwparts CLI. Every command takes --json for machine-readable output."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import PARTS, core, library, refs as res
from .paths import root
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
            "tags": e["tags"], **{k: e[k] for k in ("aliases", "manufacturer", "model", "revision", "description", "fidelity", "limitations", "product_url") if k in e}} for e in library.find(q)]
    parts = [{"ref": f"part:{n}", "doc": (f.__doc__ or "").strip().splitlines()[0]}
             for n, f in PARTS.items() if matches(n, f, q)]
    data = {"library": lib, "parts": parts}
    out(a, data, "\n".join([*(f"{x['ref']:40s} {x['format']:5s} {x['bbox_mm']}  {x['name']}" for x in lib),
                            *(f"{x['ref']:40s} generator  {x['doc']}" for x in parts)]) or "no match")
    return 0 if lib or parts else 1


def cmd_info(a) -> int:
    kind, _, name = a.ref.partition(":")
    if kind == "part":
        data = {"part": name, "doc": PARTS[name].__doc__, "params": core.param_schema(name)}
    else:
        data = library.get(name)
    out(a, data, json.dumps(data, indent=1, ensure_ascii=False))
    return 0


def cmd_make(a) -> int:
    r = core.make(a.part, **kv(a.param))
    if not r.ok:
        out(a, r.spec, "FAILED checks: " + ", ".join(c["name"] for c in r.spec["checks"] if not c["ok"]))
        return 2
    files = core.write(r, Path(a.out), a.stem, tuple(a.format.split(",")))
    out(a, {"files": files, "spec": r.spec}, "\n".join(files.values()))
    return 0


def cmd_resolve(a) -> int:
    p = res.resolve(a.ref, a.format)
    out(a, {"ref": a.ref, "path": str(p)}, str(p))
    return 0


def cmd_add(a) -> int:
    e = library.add(Path(a.file), id=a.id, name=a.name, category=a.category, tags=a.tag,
                    source=a.source, license=a.license, product_url=a.product_url)
    out(a, e, f"added library:{e['id']} {e['bbox_mm']}")
    return 0


def cmd_check(a) -> int:
    """Library integrity (files, sha256, unique ids/hashes) + every part builds with defaults."""
    problems, r = [], root()
    cat = library.load()
    for e in cat:
        f = r / "library" / e["file"]
        if not f.is_file():
            problems.append(f"{e['id']}: missing {e['file']}")
        elif a.deep and library.sha256(f) != e["sha256"]:
            problems.append(f"{e['id']}: sha256 mismatch")
    for key in ("id", "sha256"):
        seen = [e[key] for e in cat]
        problems += [f"duplicate {key}: {v}" for v in {v for v in seen if seen.count(v) > 1}]
    built = {}
    for n in PARTS:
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
    s = add("info", cmd_info, "part parameter schema or library entry: info part:screw | library:<id>")
    s.add_argument("ref")
    s = add("options", cmd_options, "list supported fastener sizes or electronic packages")
    s.add_argument("part", choices=FASTENERS + ELECTRONICS)
    s.add_argument("--size", help="metric size, e.g. M3")
    s = add("make", cmd_make, "generate a part: make screw -p size=M3 -p length=10 --out out/")
    s.add_argument("part", choices=sorted(PARTS))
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
    s.add_argument("--product-url", help="Public product listing URL including variant ID, without tracking parameters")
    s.add_argument("--id")
    s.add_argument("--name")
    s = add("check", cmd_check, "validate library catalog and build every part with defaults")
    s.add_argument("--deep", action="store_true", help="re-hash every library file (needs LFS content)")
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except (ValueError, KeyError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
