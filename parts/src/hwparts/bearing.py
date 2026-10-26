"""Single-row radial deep-groove ball bearings by designation (d x D x B table).

Geometry comes from bd_warehouse when it has the d-D-B row, otherwise from a
plain two-ring + balls model.  Seals/shields (ZZ, 2RS) are not modelled; the
suffix is parsed and recorded only.
"""

from __future__ import annotations

import math
import re

from bd_warehouse.bearing import SingleRowDeepGrooveBallBearing
from build123d import Circle, Compound, Cylinder, Pos, Sphere, extrude

from .core import Built, part

# designation: (bore d, outer D, width B, catalogue mass g or None)
BEARINGS: dict[str, tuple[float, float, float, float | None]] = {
    "623": (3, 10, 4, None), "624": (4, 13, 5, None), "625": (5, 16, 5, None), "626": (6, 19, 6, None),
    "627": (7, 22, 7, None), "608": (8, 22, 7, 12), "609": (9, 24, 7, None),
    "682": (2, 5, 2.3, None), "683": (3, 7, 3, None), "684": (4, 9, 4, None), "685": (5, 11, 5, None),
    "686": (6, 13, 5, None), "687": (7, 14, 5, None), "688": (8, 16, 5, None), "689": (9, 17, 5, None),
    "693": (3, 8, 4, None), "694": (4, 11, 4, None), "695": (5, 13, 4, None),
    "6000": (10, 26, 8, 19), "6001": (12, 28, 8, 22), "6002": (15, 32, 9, None), "6003": (17, 35, 10, None),
    "6004": (20, 42, 12, None), "6005": (25, 47, 12, None), "6006": (30, 55, 13, None),
    "6200": (10, 30, 9, 32), "6201": (12, 32, 10, 37), "6202": (15, 35, 11, None), "6203": (17, 40, 12, None),
    "6204": (20, 47, 14, None), "6205": (25, 52, 15, None),
    "6300": (10, 35, 11, None), "6301": (12, 37, 12, None), "6302": (15, 42, 13, None), "6303": (17, 47, 14, None),
}


def parse(designation: str) -> tuple[str, str]:
    m = re.fullmatch(r"(?:ball)?(\d{3,4})[-_ ]?(zz|z|2rs|2rsh|rs|open)?", designation.strip().lower())
    if not m or m.group(1) not in BEARINGS:
        raise ValueError(f"unknown bearing {designation!r}; known: {sorted(BEARINGS)}")
    return m.group(1), m.group(2) or "open"


def _fallback(d: float, D: float, B: float):
    """Inner ring + outer ring + balls (no groove, no cage)."""
    ring = 0.28 * (D - d) / 2
    ball = 0.44 * (D - d) / 2
    dm = (D + d) / 2
    h = lambda ri, ro: extrude(Circle(ro) - Circle(ri), B).move(Pos(Z=-B / 2))
    n = max(5, int(math.pi * dm / (ball * 1.35)))
    balls = [Pos(dm / 2 * math.cos(2 * math.pi * i / n), dm / 2 * math.sin(2 * math.pi * i / n), 0) * Sphere(ball / 2)
             for i in range(n)]
    return Compound([h(d / 2, d / 2 + ring), h(D / 2 - ring, D / 2), *balls])


@part
def bearing(designation: str = "608") -> Built:
    """Radial deep-groove ball bearing, e.g. 608, 608zz, 6001, 6200-2RS. Table: hwparts.bearing.BEARINGS."""
    base, seal = parse(designation)
    d, D, B, mass = BEARINGS[base]
    key = f"M{d:g}-{D:g}-{B:g}"
    if key in SingleRowDeepGrooveBallBearing.sizes("SKT"):
        shape, src = SingleRowDeepGrooveBallBearing(size=key, bearing_type="SKT"), "bd_warehouse"
    else:
        shape, src = _fallback(d, D, B), "hwparts.bearing._fallback (rings+balls)"
    bb = shape.bounding_box().size
    checks = []
    if mass:
        g = shape.volume * 7.85e-3
        checks.append({"name": "mass_vs_catalogue", "ok": abs(g - mass) / mass <= 0.35,
                       "expected_g": mass, "actual_g": round(g, 3), "tol": "35%"})
    # bore must be clear: a d-diameter pin of the full width must not intersect the part
    pin = Cylinder(d / 2 - 0.01, B + 2)
    checks.append({"name": "bore_clear", "ok": (shape & pin).volume < 1e-3, "bore_mm": d})
    return Built(shape, expect_bbox=(D, D, B), tol=0.05, info={
        "kind": "bearing", "designation": base, "seal": seal, "bore_mm": d, "outer_diameter_mm": D,
        "width_mm": B, "geometry": src, "catalogue_mass_g": mass}, checks=checks)
