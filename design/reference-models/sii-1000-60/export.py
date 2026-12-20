"""Verify STEP solids, contact access and vent cutouts after reimport."""

from itertools import combinations
from build123d import Compound, Cylinder, Pos, Rot, export_step, import_step
from assembly import model
from psu_common import post
import spec as s

obj = Compound(label="SII-1000-60", children=model())
path = "out/sii-1000-60.step"
export_step(obj, path)
check = import_step(path)
print(check.bounding_box(), len(check.solids()), flush=True)
assert len(check.solids()) == len(obj.solids())
assert all(p.is_valid and p.volume > 0 for p in check.solids())
assert (
    max(abs(a - b) for a, b in zip(check.bounding_box().size, (s.L, s.W, s.H))) < 0.001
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

parts = [(q, q.bounding_box()) for q in check.solids()]


def clear(gauge):
    bb = gauge.bounding_box()
    for q, ab in parts:
        if any(
            min(u, v) - max(i, j) < 1e-6
            for u, v, i, j in zip(ab.max, bb.max, ab.min, bb.min)
        ):
            continue
        assert not q.intersect(gauge), (ab, bb)


for x, y in s.TOP_SLOTS:
    clear(post(x, y, s.H - s.T - 1, 2.8, s.T + 2))
for y in s.FRONT_SLOTS:
    clear(Pos(s.FRONT, y, 44) * Rot(0, 90, 0) * Cylinder(1.4, 4))
for x, z in s.SIDE_SLOTS:
    clear(Pos(x, -s.W / 2, z) * Rot(90, 0, 0) * Cylinder(1.2, 4))
for y in s.SIGNAL:
    clear(Pos(-116, y, s.PCB + 3.25) * Rot(0, 90, 0) * Cylinder(0.95, 7))
for y in s.DC:
    clear(post(-108, y, s.PCB + 11, 10, s.H))
