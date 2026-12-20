"""Male/female hex standoff (brass). Presets are Harwin R20/R25/R30/R40 catalog rows."""

from __future__ import annotations

import math

from bd_warehouse.fastener import SocketHeadCapScrew
from bd_warehouse.thread import IsoThread
from build123d import Align, Cylinder, Pos, RegularPolygon, extrude

from .core import Built, part

# part number: (size, body_length, flats, male_length, female_depth) - harwin.com/products/<part>
HARWIN = {
    "R20-3000802": ("M2", 8.0, 4.0, 4.0, 4.0), "R25-3000502": ("M2.5", 5.0, 5.0, 5.0, 2.5),
    "R30-3001002": ("M3", 10.0, 5.0, 6.0, 6.0), "R40-3001002": ("M4", 10.0, 7.0, 8.0, 6.5),
}
MIN_WALL = 0.25  # mm radial wall between the tapped bore and the hex flats
END_MARGIN = 0.35  # keep helix off the planar end so the STEP bbox stays exact


def _tap_drill(sz: str) -> float:
    return float(SocketHeadCapScrew(sz, length=1.0, fastener_type="iso4762", simple=True).tap_hole_diameters["Soft"])


def _stud_threads(d: float, pitch: float, length: float, z0: float):
    thread = IsoThread(major_diameter=d, pitch=pitch, length=length, external=True,
                       end_finishes=("square", "square"), simple=False).locate(Pos(Z=z0))
    env = Cylinder(d / 2 + 0.001, length, align=(Align.CENTER, Align.CENTER, Align.MIN)).move(Pos(Z=z0))
    margin = max(END_MARGIN, pitch / 2)
    return [p for p in thread.intersect(env) if p.bounding_box().max.Z <= z0 + length - margin]


@part
def standoff(size: str = "M3", body_length: float = 10, flats: float = 5, male_length: float = 6,
             female_depth: float = 6, preset: str | None = None, threads: bool = False) -> Built:
    """Hex standoff / spacer / pillar, male thread on top, tapped bore below. preset=R30-3001002 etc. overrides the dimensions."""
    if preset:
        if preset not in HARWIN:
            raise ValueError(f"unknown preset {preset!r}; choose {sorted(HARWIN)}")
        size, body_length, flats, male_length, female_depth = HARWIN[preset]
    from .fastener import metric
    sz = metric(size)
    d, pitch = (float(v) for v in sz[1:].split("-"))
    if female_depth > body_length:
        raise ValueError("female_depth cannot exceed body_length")
    tap = _tap_drill(sz)
    if flats < d + 2 * MIN_WALL + 0.01:
        raise ValueError(f"flats {flats} too small for {sz}: need >= {d + 2 * MIN_WALL + 0.01:.2f}")
    body = extrude(RegularPolygon(flats / math.sqrt(3), side_count=6, major_radius=True).faces()[0], amount=body_length)
    bore = Cylinder(tap / 2, female_depth, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if threads:
        bore = bore.fuse(IsoThread(major_diameter=d + 0.01, pitch=pitch, length=female_depth, external=False,
                                   end_finishes=("fade", "square"), interference=0.0, simple=False))
    male = Cylinder(d / 2, male_length, align=(Align.CENTER, Align.CENTER, Align.MIN)).move(Pos(Z=body_length))
    if threads:
        for piece in _stud_threads(d, pitch, male_length, body_length):
            male = male.fuse(piece)
    shape = body.cut(bore).fuse(male)
    return Built(shape, density=8.5,
                 info={"kind": "standoff", "size": sz, "body_length_mm": body_length, "flats_mm": flats,
                       "male_length_mm": male_length, "female_depth_mm": female_depth, "tap_drill_mm": tap,
                       "overall_length_mm": body_length + male_length, "preset": preset,
                       "threaded_geometry": threads, "material": "brass"},
                 checks=[{"name": "overall_length",
                          "ok": abs(shape.bounding_box().size.Z - (body_length + male_length)) <= 0.05,
                          "expected": body_length + male_length,
                          "actual": round(shape.bounding_box().size.Z, 4)}])
