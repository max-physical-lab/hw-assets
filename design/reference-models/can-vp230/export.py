"""Export, re-import, check the assembly and cable ports."""

from itertools import combinations
from math import isclose, pi
from build123d import Axis, GeomType, Compound, Pos, Rot, Cylinder, import_step, export_step
from assembly import OUT, model, disk
import spec as s

obj = Compound(label="CAN VP230", children=model())
path = OUT / "can-vp230.step"
export_step(obj, path)
check = import_step(path)
print(check.bounding_box(), len(check.solids()), flush=True)
assert len(check.solids()) == len(obj.solids())
assert [p.label for p in check.children] == [p.label for p in obj.children]
assert all(p.is_valid and p.volume > 0 for p in check.solids())
assert (
    max(
        abs(a - b)
        for a, b in zip(
            check.bounding_box().size, (s.L + s.EXT, s.W, s.TERM_H + s.TAIL)
        )
    )
    < 0.001
)
for group in check.children:
    parts = [(p.label, q, q.bounding_box()) for p in group.children for q in p.solids()]
    for (n, a, ab), (m, b, bb) in combinations(parts, 2):
        if any(
            min(u, v) - max(i, j) < 1e-6
            for u, v, i, j in zip(ab.max, bb.max, ab.min, bb.min)
        ):
            continue
        hit = a & b
        assert not hit or hit.volume < 1e-6, (n, m, hit.volume, ab, bb)
for x, y, d in s.HOLES:
    tool = disk(x, y, -1, d - 0.02, 4)
    assert not any(q & tool for q in check.children[0].solids())
for y in [-s.BUS / 2, s.BUS / 2]:
    gauge = Pos(12, y, s.T + s.WIRE_H) * Rot(0, 90, 0) * Cylinder(1.2, 5.8)
    assert not any(q & gauge for q in check.children[-1].solids())

# Check the actual exported pin geometry independently of construction.

headers = check.children[1]
pins, spacers = headers.children[:2]
assert len(pins.solids()) == len(spacers.solids()) == 4
spacer_top = spacers.bounding_box().max.Z
for y, pin in zip(
    sorted(s.LOGIC_Y), sorted(pins.solids(), key=lambda p: p.bounding_box().center().Y)
):
    bb = pin.bounding_box()
    assert abs(bb.center().Y - y) < 1e-5 and abs(bb.size.Y - s.POST) < 1e-5
    assert abs(bb.min.X + s.L / 2 + s.EXT) < 1e-5
    assert (
        abs(bb.min.Z - (s.T - s.TAIL)) < 1e-5
        and abs(bb.max.Z - s.PIN_Z - s.POST / 2) < 1e-5
    )
    assert bb.max.Z - s.POST - spacer_top > 0.5
    arcs = sorted(pin.faces().filter_by(GeomType.CYLINDER), key=lambda f: f.radius)
    assert len(arcs) == 2
    for f, r in zip(arcs, [s.BEND_R - s.POST / 2, s.BEND_R + s.POST / 2]):
        assert isclose(f.radius, r, abs_tol=1e-6)
        assert isclose(f.area, pi * r * s.POST / 2, abs_tol=1e-6)
    for face in (pin.faces().sort_by(Axis.X)[0], pin.faces().sort_by(Axis.Z)[0]):
        assert 0 < face.area < s.POST**2
print(
    "Pin horizontal centre and underside clearance (mm)",
    s.PIN_Z,
    s.PIN_Z - s.POST / 2 - spacer_top,
)
export_step(Compound(children=[pins, spacers]), OUT / "logic.step")
