from itertools import combinations
from build123d import Compound, export_step, import_step, Pos, Cylinder
from assembly import model, OUT
import spec as s

obj = Compound(label="Mini_4R7", children=model())
path = OUT / "mini-4r7.step"
export_step(obj, path)
again = import_step(path)
print(path, again.bounding_box(), len(again.solids()), flush=True)
assert [p.label for p in obj.children] == [p.label for p in again.children]
assert len(obj.solids()) == len(again.solids())
assert (
    max(abs(a - b) for a, b in zip(again.bounding_box().size, (s.L, s.W, s.H))) < 0.001
)
assert all(b.is_valid and b.volume > 0 for b in again.solids())
for y in s.ROWS:
    for sign in (-1, 1):
        for x in (s.L / 2, s.L / 2 - s.INSET):
            gauge = Pos(sign * x, y, s.H / 2) * Cylinder(s.D / 2 - 0.01, s.H + 1)
            assert not (again & gauge)
for part in again.children:
    items = [(p.label, b, b.bounding_box()) for p in part.children for b in p.solids()]
    for (label, a, box_a), (other, b, box_b) in combinations(items, 2):
        if any(
            min(u, v) - max(i, j) < 1e-6
            for u, v, i, j in zip(box_a.max, box_b.max, box_a.min, box_b.min)
        ):
            continue
        common = a & b
        assert not common or common.volume < 1e-6, (label, other, common.volume)
