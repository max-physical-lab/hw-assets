"""Export, re-import, check the assembly and cable ports."""

from itertools import combinations
from build123d import Compound, Pos, Rot, Cylinder, import_step, export_step
from assembly import OUT, model, post
import spec as s

obj = Compound(label="MOS Trigger", children=model())
path = OUT / "mos-trigger-33x16.step"
export_step(obj, path)
check = import_step(path)
print(check.bounding_box(), len(check.solids()), flush=True)
assert len(check.solids()) == len(obj.solids())
assert [p.label for p in check.children] == [p.label for p in obj.children]
assert all(p.is_valid and p.volume > 0 for p in check.solids())
assert (
    max(
        abs(a - b)
        for a, b in zip(check.bounding_box().size, (s.L, s.W, s.TERM_H + s.TAIL))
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


def clear(tool):
    bounds = tool.bounding_box()
    for p in check.solids():
        bb = p.bounding_box()
        if all(
            min(u, v) > max(i, j)
            for u, v, i, j in zip(bounds.max, bb.max, bounds.min, bb.min)
        ):
            assert not p.intersect(tool), (bounds, bb)


for x, y, d in s.MOUNTS + s.LOGIC:
    clear(post(x, y, -1, d - 0.05, 5))
for x in s.POLES:
    for sign in (-1, 1):
        clear(Pos(x, sign * 6, s.T + 3.4) * Rot(90, 0, 0) * Cylinder(1.22, 6.5))
        clear(post(x, sign * 4.1, s.T + 9.45, 3.6, 2))
