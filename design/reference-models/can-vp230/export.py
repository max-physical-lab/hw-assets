"""Export, re-import, check the assembly and cable ports."""

from itertools import combinations
from build123d import Compound, Pos, Rot, Cylinder, import_step, export_step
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
