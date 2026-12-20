"""Round-trip validation in mm."""

from itertools import combinations
from build123d import Compound, export_step, import_step
from assembly import OUT, model, disk
import spec as s

obj = Compound(label="BMI270_V1_3", children=model())
path = OUT / "bmi270-v13.step"
export_step(obj, path)
board = import_step(path)
header = import_step(OUT / "header-1x10.step")
for group in [board, header]:
    print(group.label, group.bounding_box(), len(group.solids()), flush=True)
    assert group.solids() and all(b.is_valid and b.volume > 0 for b in group.solids())
assert len(board.solids()) == len(obj.solids())
assert [p.label for p in board.children] == [p.label for p in obj.children]
assert (
    max(
        abs(a - b)
        for a, b in zip(board.bounding_box().size, (s.W, s.H, s.T + s.AUX[2]))
    )
    < 0.001
)
for x, y, d in [(*p, s.MOUNT_D) for p in s.MOUNTS] + [
    (x, y, s.BORE) for x, y, _ in s.PADS
]:
    tool = disk(x, y, d - 0.01, 4, -0.5)
    for body in board.solids():
        bb = body.bounding_box()
        if (
            bb.min.X > x + d / 2
            or bb.max.X < x - d / 2
            or bb.min.Y > y + d / 2
            or bb.max.Y < y - d / 2
        ):
            continue
        hit = body & tool
        assert not hit or hit.volume < 1e-7, (x, y, hit.volume, bb)
for group in board.children:
    boxes = [(a, a.bounding_box()) for a in group.solids()]
    for (a, ab), (b, bb) in combinations(boxes, 2):
        if any(
            min(u, v) - max(i, j) < 1e-6
            for u, v, i, j in zip(ab.max, bb.max, ab.min, bb.min)
        ):
            continue
        common = a & b
        assert not common or common.volume < 1e-7, (ab, bb, common.volume)
