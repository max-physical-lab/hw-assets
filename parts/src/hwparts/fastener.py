"""ISO metric screws, nuts, washers, heat-set inserts (geometry: bd_warehouse)."""

from __future__ import annotations

import csv
from importlib.resources import files
import math
import re

from bd_warehouse.fastener import (
    CheeseHeadWasher, isolate_fastener_type, ButtonHeadScrew, CheeseHeadScrew, CounterSunkScrew, HeatSetNut, HexHeadScrew, HexNut,
    PanHeadScrew, PlainWasher, SetScrew, SocketHeadCapScrew,
)

from .core import Built, part

PITCH = {1.6: .35, 2: .4, 2.5: .45, 3: .5, 4: .7, 5: .8, 6: 1, 8: 1.25, 10: 1.5, 12: 1.75, 16: 2, 20: 2.5}

HEAD_ALIASES = {"丸頭": "button", "圓頭": "button", "杯頭": "socket", "扁頭": "pan", "盤頭": "pan",
                "沉頭": "countersunk", "六角頭": "hex", "止付": "set", "圓柱頭": "cheese"}


# bd_warehouse 0.3.0 lacks an M2 button. Use its head generator with
# approximate profile and drive, never label these dimensions ISO 7380.
class _M2Button(ButtonHeadScrew):
    fastener_data = {"M2-0.4": {"approx:" + key: str(value) for key, value in
                                dict(dk=3.8, dl=1.8, k=1.1, rf=2.45, s=1.3, t=.65).items()}}


class _MetricNut(HexNut):
    # ISO 4035 M3 coarse pitch is 0.5, miskeyed as M3-0.45 in bd_warehouse 0.3.0.
    fastener_data = HexNut.fastener_data.copy()
    fastener_data["M3-0.5"] = {**fastener_data["M3-0.5"],
                               **{k: v for k, v in fastener_data.pop("M3-0.45").items() if v}}


def _insert_table():
    # bd_warehouse 0.3.0 keeps only the last row of each key. Several
    # makers share a key (e.g. M5-0.8-5.8), each in separate columns.
    rows = {}
    with files("bd_warehouse").joinpath("data", "heatset_nut_parameters.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = row.pop("Size")
            rows.setdefault(key, {}).update({k: v for k, v in row.items() if v})
    return rows


class _HeatSetNut(HeatSetNut):
    fastener_data = _insert_table()

    @classmethod
    def types(cls):
        return {k.split(":")[0] for row in cls.fastener_data.values() for k in row}


# head -> (class, default ISO standard)
HEADS = {
    "socket": (SocketHeadCapScrew, "iso4762"), "button": (ButtonHeadScrew, "iso7380_1"),
    "countersunk": (CounterSunkScrew, "iso10642"), "hex": (HexHeadScrew, "iso4017"),
    "pan": (PanHeadScrew, "iso1580"), "cheese": (CheeseHeadScrew, "iso1207"), "set": (SetScrew, "iso4026"),
}
NUTS = {"hex": "iso4032", "thin": "iso4035", "high": "iso4033"}
WASHERS = {"plain": "iso7089", "small": "iso7092", "large": "iso7093", "thick": "iso7094"}


def _screw_type(head, size):
    if size == "M2-0.4":
        if head == "button":
            return _M2Button, "approx"
        if head == "countersunk":
            return CounterSunkScrew, "iso7046"
    return HEADS[head]


def _lengths(cls, standard, row):
    lengths = cls.nominal_length_range.get(standard)
    if not lengths or not row.get("short") or not row.get("long"):
        return None
    # bd_warehouse 0.3.0 nominal_screw_lengths.csv joins 6 and 8 into 68.
    if standard == "iso1580" and 68 in lengths:
        lengths = sorted((set(lengths) - {68}) | {6, 8})
    return [x for x in lengths if float(row["short"]) <= x <= float(row["long"])]


def _washer_type(kind):
    return CheeseHeadWasher if kind == "small" else PlainWasher


def options(part: str, size: str | None = None) -> dict:
    """List default-standard metric sizes directly from the tables, without CAD."""
    target = metric(size, part != "washer") if size else None
    variants = []
    if part == "screw":
        for head, (cls, standard) in HEADS.items():
            sizes = set(cls.sizes(standard))
            if head in ("button", "countersunk"):
                sizes.add("M2-0.4")
            for sz in sorted(sizes):
                if not sz.startswith("M") or (target and target != sz):
                    continue
                typ, std = _screw_type(head, sz)
                row = isolate_fastener_type(std, {sz: typ.fastener_data[sz]})[sz]
                variants.append(dict(size=sz, head=head, standard=std, lengths_mm=_lengths(typ, std, row)))
    elif part in ("nut", "washer"):
        for kind, std in (NUTS if part == "nut" else WASHERS).items():
            cls = _MetricNut if part == "nut" else _washer_type(kind)
            for sz in cls.sizes(std):
                if sz.startswith("M") and (not target or target == sz):
                    variants.append(dict(size=sz, kind=kind, standard=std))
    elif part == "heatset":
        for maker in sorted(_HeatSetNut.types()):
            for key, row in isolate_fastener_type(maker, _HeatSetNut.fastener_data).items():
                sz = "-".join(key.split("-")[:2])
                if sz.startswith("M") and (not target or target == sz):
                    variants.append(dict(size=sz, manufacturer=maker, height=float(row["m"]),
                                         diameter=float(row["s"]), catalog_key=key))
    else:
        raise ValueError(f"unknown fastener family {part!r}")
    return {"part": part, "variants": variants}


def metric(size: str, with_pitch: bool = True) -> str:
    """'M3' -> 'M3-0.5' (coarse pitch); 'M3-0.5' passes through."""
    m = re.fullmatch(r"[Mm](\d+(?:\.\d+)?)(?:[-x](\d+(?:\.\d+)?))?", size.strip())
    if not m:
        raise ValueError(f"bad metric size {size!r}; use M3 or M3-0.5")
    d = float(m.group(1))
    p = float(m.group(2)) if m.group(2) else PITCH.get(d)
    if with_pitch and p is None:
        raise ValueError(f"no coarse pitch known for M{d:g}; give M{d:g}-<pitch>")
    f = lambda v: format(v, "g")
    return f"M{f(d)}-{f(p)}" if with_pitch else f"M{f(d)}"


def _dia(size: str) -> float:
    return float(re.match(r"M(\d+(?:\.\d+)?)", metric(size)).group(1))


@part
def screw(size: str = "M3", length: float = 10, head: str = "socket", standard: str | None = None,
          threads: bool = False) -> Built:
    """ISO metric screw / bolt / machine screw (M1.6-M20). head: socket|button|countersunk|hex|pan|cheese|set. threads=True models the helix."""
    head = HEAD_ALIASES.get(head, head)
    if not math.isfinite(length) or length <= 0:
        raise ValueError("length must be finite and positive")
    if head not in HEADS:
        raise ValueError(f"unknown head {head!r}; choose {sorted(HEADS)}")
    sz = metric(size)
    cls, std = _screw_type(head, sz)
    std = standard or std
    if sz not in cls.sizes(std):
        raise ValueError(f"{sz} not in {std}; choose {cls.sizes(std)}")
    s = cls(sz, length=length, fastener_type=std, simple=not threads)
    d = _dia(size)
    hh = 0.0 if head == "set" else s.head_height
    overall = length if head == "countersunk" else length + hh
    nl = _lengths(cls, std, s.screw_data)
    lo, hi = (nl[0], nl[-1]) if nl else (None, None)
    info = {"kind": "screw", "head": head, "standard": std, "size": sz, "length_mm": length,
            "head_height_mm": hh, "head_diameter_mm": None if head == "set" else s.head_diameter,
            "threaded_geometry": threads, "standard_length_range_mm": [lo, hi]}
    info["length_basis"] = "overall" if head in ("countersunk", "set") else "under_head"
    if std == "approx":
        info.update(source="https://momokeebs.com/products/m2-screws",
                    fidelity="Approximate M2 head envelope, estimated drive and radius")
    return Built(s, expect_bbox=None, info=info, checks=[
        {"name": "overall_length", "ok": abs(s.bounding_box().size.Z - overall) <= 0.05,
         "expected": overall, "actual": round(s.bounding_box().size.Z, 4)},
        {"name": "shank_diameter", "ok": s.bounding_box().size.X >= d - 0.01, "nominal": d},
    ])


@part
def nut(size: str = "M3", kind: str = "hex", threads: bool = False) -> Built:
    """ISO metric hex nut (M1.6-M20). kind: hex (ISO 4032) | thin (4035) | high (4033)."""
    sz, std = metric(size), NUTS[kind]
    n = _MetricNut(sz, fastener_type=std, simple=not threads)
    bb = n.bounding_box().size
    return Built(n, info={"kind": "nut", "nut": kind, "standard": std, "size": sz,
                          "thickness_mm": n.nut_thickness, "across_corners_mm": n.nut_diameter,
                          "threaded_geometry": threads},
                 checks=[{"name": "thickness", "ok": abs(bb.Z - n.nut_thickness) <= 0.05,
                          "expected": n.nut_thickness, "actual": round(bb.Z, 4)}])


@part
def washer(size: str = "M3", kind: str = "plain") -> Built:
    """ISO metric flat washer (M1.6-M20). kind: plain (ISO 7089) | small (7092) | large (7093) | thick (7094)."""
    std = WASHERS[kind]
    w = _washer_type(kind)(metric(size, False), fastener_type=std)
    bb = w.bounding_box().size
    return Built(w, expect_bbox=(w.washer_diameter, w.washer_diameter, w.washer_thickness),
                 info={"kind": "washer", "washer": kind, "standard": std, "size": metric(size, False),
                       "outer_diameter_mm": w.washer_diameter, "thickness_mm": w.washer_thickness})


@part
def heatset(size: str = "M3", height: float | None = None, manufacturer: str = "ruthex",
            threads: bool = False, catalog_key: str | None = None) -> Built:
    """Heat-set threaded insert (brass, for 3D prints) from the bd_warehouse manufacturer catalog (shortest row for the size unless height given)."""
    sz = metric(size)
    m = lambda k: float(_HeatSetNut.fastener_data[k][f"{manufacturer}:m"])
    rows = sorted((k for k in _HeatSetNut.sizes(manufacturer) if k.startswith(sz + "-")), key=m)
    if catalog_key is not None:
        rows = [k for k in rows if k == catalog_key]
    if height is not None:
        rows = [k for k in rows if abs(m(k) - height) < 1e-6]
    if not rows:
        raise ValueError(f"no {manufacturer} heat-set for {sz} height={height}; "
                         f"have {[(k, m(k)) for k in _HeatSetNut.sizes(manufacturer) if k.startswith(sz + '-')]}")
    key = rows[0]
    h = _HeatSetNut(key, fastener_type=manufacturer, simple=not threads)
    raw = _HeatSetNut.fastener_data[key]
    od, ht = float(raw[f"{manufacturer}:s"]), float(raw[f"{manufacturer}:m"])
    bb = h.bounding_box().size
    return Built(h, density=8.5, info={"kind": "heatset", "catalog_key": key, "manufacturer": manufacturer,
                                       "catalog_od_mm": od, "catalog_height_mm": ht},
                 checks=[{"name": "catalog_height", "ok": abs(bb.Z - ht) <= 0.1, "expected": ht,
                          "actual": round(bb.Z, 4)}])
