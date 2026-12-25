"""Part registry, validation and STEP/STL/JSON export.

A part is a plain function ``f(**params) -> Built``.  ``make`` runs it, applies
the validity checks and returns a ``Result``; ``write`` exports the files.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import types
from dataclasses import dataclass, field
from importlib.metadata import version
from pathlib import Path
from typing import Any, Callable, get_type_hints

from build123d import export_step, export_stl

from .paths import fingerprint, staged

# Taken while the generators load, so a later edit of their files cannot label geometry this process still builds the old way.
FINGERPRINT = fingerprint()
PARTS: dict[str, Callable[..., "Built"]] = {}


@dataclass
class Built:
    """What a part function returns: geometry plus what it promises about it."""

    shape: Any
    expect_bbox: tuple[float, float, float] | None = None  # sorted-axis-free: compared per X,Y,Z
    tol: float = 0.05  # mm, applies to expect_bbox and expect_volume (relative 1%)
    density: float = 7.85  # g/cm3 (steel)
    info: dict[str, Any] = field(default_factory=dict)  # part-specific facts for the JSON
    checks: list[dict[str, Any]] = field(default_factory=list)  # extra {name, ok, ...}
    extras: dict[str, Any] = field(default_factory=dict)  # name -> shape, exported as <name>_<extra>


@dataclass
class Result:
    part: str
    params: dict[str, Any]
    built: Built
    spec: dict[str, Any]

    @property
    def ok(self) -> bool:
        return all(c["ok"] for c in self.spec["checks"])


def part(fn: Callable[..., Built]) -> Callable[..., Built]:
    PARTS[fn.__name__] = fn
    return fn


def param_schema(name: str) -> dict[str, dict[str, Any]]:
    fn = PARTS[name]
    hints = get_type_hints(fn)
    return {
        p.name: {"type": getattr(hints.get(p.name), "__name__", "str"),
                 "default": None if p.default is p.empty else p.default,
                 "required": p.default is p.empty}
        for p in inspect.signature(fn).parameters.values()
    }


def coerce(name: str, raw: dict[str, Any]) -> dict[str, Any]:
    """Cast CLI/URL strings to the annotated parameter types; reject unknown keys."""
    hints = get_type_hints(PARTS[name])
    sig = inspect.signature(PARTS[name]).parameters
    out = {}
    for k, v in raw.items():
        if k not in sig:
            raise ValueError(f"{name}: unknown parameter {k!r}; valid: {sorted(sig)}")
        t = hints.get(k, str)
        if isinstance(t, types.UnionType):  # e.g. str | None
            t = next(a for a in t.__args__ if a is not type(None))
        if isinstance(v, str):
            v = (v.lower() in ("1", "true", "yes")) if t is bool else t(v)
        out[k] = v
    return out


def _check(name: str, ok: bool, **kw: Any) -> dict[str, Any]:
    return {"name": name, "ok": bool(ok), **kw}


def make(name: str, **params: Any) -> Result:
    if name not in PARTS:
        raise KeyError(f"unknown part {name!r}; available: {sorted(PARTS)}")
    params = coerce(name, params)
    resolved = {k: v for k, v in inspect.signature(PARTS[name]).parameters.items()}
    full = {k: params.get(k, p.default) for k, p in resolved.items()}
    b = PARTS[name](**params)
    s = b.shape
    bb = s.bounding_box().size
    checks = [
        _check("valid_solid", s.is_valid and len(s.solids()) >= 1, solids=len(s.solids())),
        _check("positive_volume", s.volume > 0, volume_mm3=round(float(s.volume), 4)),
    ]
    if b.expect_bbox is not None:
        got = (bb.X, bb.Y, bb.Z)
        checks.append(_check("bbox", all(abs(g - e) <= b.tol for g, e in zip(got, b.expect_bbox)),
                             expected=list(b.expect_bbox), actual=[round(g, 4) for g in got], tol_mm=b.tol))
    checks += b.checks
    spec = {
        "part": name, "params": full, "units": "mm",
        "volume_mm3": round(float(s.volume), 4),
        "mass_g": round(float(s.volume) * b.density * 1e-3, 4), "density_g_cm3": b.density,
        "bbox_mm": [round(bb.X, 4), round(bb.Y, 4), round(bb.Z, 4)],
        "solids": len(s.solids()), **b.info, "checks": checks,
        "generator": {"hwparts": version("hwparts"), "build123d": version("build123d")},
    }
    return Result(name, full, b, spec)


def cache_key(name: str, params: dict[str, Any]) -> str:
    bound = inspect.signature(PARTS[name]).bind(**params)
    bound.apply_defaults()
    # CLI lengths are floats even when a default was written as an integer.
    for key, hint in get_type_hints(PARTS[name]).items():
        if hint is float and key in bound.arguments:
            bound.arguments[key] = float(bound.arguments[key])
    blob = json.dumps([name, bound.arguments, version("hwparts"), FINGERPRINT],
                      sort_keys=True, default=str)
    return f"{name}-{hashlib.sha1(blob.encode()).hexdigest()[:10]}"


def export(shape: Any, out: Path, fmt: str) -> None:
    """Write `shape` to `out` as STEP or STL; `out` appears complete or not at all."""
    with staged(out) as tmp:
        if not (export_step if fmt == "step" else export_stl)(shape, str(tmp)):
            raise RuntimeError(f"{out} could not be written")
        _refuse_cut_short(tmp, out, fmt)


def _refuse_cut_short(file: Path, out: Path, fmt: str) -> None:
    # OCCT reports success when the last buffered write fails on a full disk, so the file itself has to prove it is whole.
    size = file.stat().st_size
    with file.open("rb") as stream:
        if fmt == "stl":  # binary: 80-byte header, triangle count, 50 bytes per triangle
            need = 84 + 50 * int.from_bytes(stream.read(84)[80:], "little")
            fault = None if size == need else f"it has {size} bytes and its header calls for {need}"
        else:
            stream.seek(max(0, size - 64))
            whole = stream.read().rstrip().endswith(b"END-ISO-10303-21;")
            fault = None if whole else f"it stops after {size} bytes without END-ISO-10303-21;"
    if fault:
        raise RuntimeError(f"{out} could not be written whole: {fault}; is the disk full?")


def write(r: Result, out_dir: Path, stem: str | None = None, formats: tuple[str, ...] = ("step", "stl")) -> dict[str, str]:
    """Export STEP/STL (+extras) and the JSON spec; returns {kind: path}."""
    if unknown := set(formats) - {"step", "stl"}:
        raise ValueError(f"cannot write {', '.join(sorted(unknown))}; available: step, stl")
    if not r.ok:
        bad = [c["name"] for c in r.spec["checks"] if not c["ok"]]
        raise RuntimeError(f"{r.part}: validity checks failed: {bad}")
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = stem or r.part
    files: dict[str, str] = {}
    for suffix, shape in [("", r.built.shape), *[(f"_{k}", v) for k, v in r.built.extras.items()]]:
        for fmt in formats:
            p = out_dir / f"{stem}{suffix}.{fmt}"
            export(shape, p, fmt)
            files[f"{fmt}{suffix}"] = str(p)
    r.spec["files"] = {k: Path(v).name for k, v in files.items()}
    jp = out_dir / f"{stem}.json"
    with staged(jp) as tmp:
        tmp.write_text(json.dumps(r.spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    files["json"] = str(jp)
    return files


# Decorated generators register here only when a caller needs the CAD core.
from . import bearing, electronics, fastener, gear, standoff  # noqa: E402, F401
