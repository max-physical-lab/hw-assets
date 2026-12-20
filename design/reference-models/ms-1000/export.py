"""Verify STEP solids, contact access and mounting cutouts after reimport."""

from itertools import combinations
from build123d import Compound, Cylinder, Pos, Rot, export_step, import_step
from assembly import model
from psu_common import post
import spec as s

obj = Compound(label="MS-1000", children=model())
path = "out/ms-1000.step"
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


for x in (-s.MOUNT[0] / 2, s.MOUNT[0] / 2):
    for y in (-s.MOUNT[1] / 2, s.MOUNT[1] / 2):
        clear(post(x, y, -1, s.D - 0.1, 68))
        clear(post(x, y, s.T + 0.01, 8, 65))
for y in s.CONTACTS:
    clear(post(s.TX, y, 19, 6, 48))
for y in s.VENTS:
    clear(Pos(s.FRONT, y, 49) * Rot(0, 90, 0) * Cylinder(1.4, 5))

# Isolate the terminal block for a close-up without the side panels.
export_step(Compound(children=[check.children[-1]]), "out/strip.step")
