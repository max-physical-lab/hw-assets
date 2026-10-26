"""ISO metric screws, nuts, washers, heat-set inserts (geometry: bd_warehouse)."""

from __future__ import annotations

import re

from bd_warehouse.fastener import (
    ButtonHeadScrew, CheeseHeadScrew, CounterSunkScrew, HeatSetNut, HexHeadScrew, HexNut,
    PanHeadScrew, PlainWasher, SetScrew, SocketHeadCapScrew,
)

from .core import Built, part

PITCH = {1.6: .35, 2: .4, 2.5: .45, 3: .5, 4: .7, 5: .8, 6: 1, 8: 1.25, 10: 1.5, 12: 1.75, 16: 2, 20: 2.5}

# head -> (class, default ISO standard)
HEADS = {
    "socket": (SocketHeadCapScrew, "iso4762"), "button": (ButtonHeadScrew, "iso7380_1"),
    "countersunk": (CounterSunkScrew, "iso10642"), "hex": (HexHeadScrew, "iso4017"),
    "pan": (PanHeadScrew, "iso1580"), "cheese": (CheeseHeadScrew, "iso1207"), "set": (SetScrew, "iso4026"),
}
NUTS = {"hex": "iso4032", "thin": "iso4035", "high": "iso4033"}
WASHERS = {"plain": "iso7089", "small": "iso7092", "large": "iso7093", "thick": "iso7094"}


def metric(size: str, with_pitch: bool = True) -> str:
    """'M3' -> 'M3-0.5' (coarse pitch); 'M3-0.5' passes through."""
    m = re.fullmatch(r"[Mm](\d+(?:\.\d+)?)(?:[-x](\d+(?:\.\d+)?))?", size.strip())
    if not m:
        raise ValueError(f"bad metric size {size!r}; use M3 or M3-0.5")
    d = float(m.group(1))
    p = float(m.group(2)) if m.group(2) else PITCH.get(d)
    if p is None:
        raise ValueError(f"no coarse pitch known for M{d:g}; give M{d:g}-<pitch>")
    f = lambda v: format(v, "g")
    return f"M{f(d)}-{f(p)}" if with_pitch else f"M{f(d)}"


def _dia(size: str) -> float:
    return float(re.match(r"M(\d+(?:\.\d+)?)", metric(size)).group(1))


@part
def screw(size: str = "M3", length: float = 10, head: str = "socket", standard: str | None = None,
          threads: bool = False) -> Built:
    """ISO metric screw / bolt / machine screw (M1.6-M20). head: socket|button|countersunk|hex|pan|cheese|set. threads=True models the helix."""
    if head not in HEADS:
        raise ValueError(f"unknown head {head!r}; choose {sorted(HEADS)}")
    cls, std = HEADS[head]
    std = standard or std
    sz = metric(size)
    if sz not in cls.sizes(std):
        raise ValueError(f"{sz} not in {std}; choose {cls.sizes(std)}")
    s = cls(sz, length=length, fastener_type=std, simple=not threads)
    d = _dia(size)
    hh = 0.0 if head == "set" else s.head_height
    nl = s.nominal_lengths
    lo, hi = (nl[0], nl[-1]) if nl else (None, None)
    info = {"kind": "screw", "head": head, "standard": std, "size": sz, "length_mm": length,
            "head_height_mm": hh, "head_diameter_mm": None if head == "set" else s.head_diameter,
            "threaded_geometry": threads, "standard_length_range_mm": [lo, hi]}
    return Built(s, expect_bbox=None, info=info, checks=[
        {"name": "overall_length", "ok": abs(s.bounding_box().size.Z - (length + hh)) <= 0.05,
         "expected": length + hh, "actual": round(s.bounding_box().size.Z, 4)},
        {"name": "shank_diameter", "ok": s.bounding_box().size.X >= d - 0.01, "nominal": d},
    ])


@part
def nut(size: str = "M3", kind: str = "hex", threads: bool = False) -> Built:
    """ISO metric hex nut (M1.6-M20). kind: hex (ISO 4032) | thin (4035) | high (4033)."""
    sz, std = metric(size), NUTS[kind]
    n = HexNut(sz, fastener_type=std, simple=not threads)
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
    w = PlainWasher(metric(size, False), fastener_type=std)
    bb = w.bounding_box().size
    return Built(w, expect_bbox=(w.washer_diameter, w.washer_diameter, w.washer_thickness),
                 info={"kind": "washer", "washer": kind, "standard": std, "size": metric(size, False),
                       "outer_diameter_mm": w.washer_diameter, "thickness_mm": w.washer_thickness})


@part
def heatset(size: str = "M3", height: float | None = None, manufacturer: str = "ruthex",
            threads: bool = False) -> Built:
    """Heat-set threaded insert (brass, for 3D prints) from the bd_warehouse manufacturer catalog (shortest row for the size unless height given)."""
    sz = metric(size)
    m = lambda k: float(HeatSetNut.fastener_data[k][f"{manufacturer}:m"])
    rows = sorted((k for k in HeatSetNut.sizes(manufacturer) if k.startswith(sz + "-")), key=m)
    if height is not None:
        rows = [k for k in rows if abs(m(k) - height) < 1e-6]
    if not rows:
        raise ValueError(f"no {manufacturer} heat-set for {sz} height={height}; "
                         f"have {[(k, m(k)) for k in HeatSetNut.sizes(manufacturer) if k.startswith(sz + '-')]}")
    key = rows[0]
    h = HeatSetNut(key, fastener_type=manufacturer, simple=not threads)
    raw = HeatSetNut.fastener_data[key]
    od, ht = float(raw[f"{manufacturer}:s"]), float(raw[f"{manufacturer}:m"])
    bb = h.bounding_box().size
    return Built(h, density=8.5, info={"kind": "heatset", "catalog_key": key, "manufacturer": manufacturer,
                                       "catalog_od_mm": od, "catalog_height_mm": ht},
                 checks=[{"name": "catalog_height", "ok": abs(bb.Z - ht) <= 0.1, "expected": ht,
                          "actual": round(bb.Z, 4)}])
