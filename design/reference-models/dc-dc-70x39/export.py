"""Export coloured subassemblies and verify their STEP round trips."""

from build123d import Compound, export_step, import_step
from assembly import OUT, model
import spec as s

parts = model()
for suffix, group in [("", parts), ("-open", parts[:-1])]:
    path = OUT / f"dc-dc-70x39{suffix}.step"
    obj = Compound(label="DC_DC", children=group)
    export_step(obj, path)
    check = import_step(path)
    print(path, check.bounding_box(), len(check.solids()), flush=True)
    print([(c.label, len(c.solids())) for c in check.children], len(obj.solids()))
    assert len(check.solids()) == len(obj.solids())
    assert all(b.is_valid and b.volume > 0 for b in check.solids())
    assert [p.label for p in check.children] == [p.label for p in group]
    assert (
        max(abs(a - b) for a, b in zip(check.bounding_box().size, (s.L, s.W, s.H)))
        < 0.001
    )
    if not suffix:
        tray, hardware, board, lid = check.children
        # Translation +Z clears continuously. Side rails are outside the lid
        # span and all high components lie between the two end returns.
        assert all(
            abs(y) > s.SPAN / 2
            for b in hardware.solids()
            if b.bounding_box().max.Z > 20
            for y in [b.bounding_box().min.Y, b.bounding_box().max.Y]
        )
        for b in board.solids():
            bb = b.bounding_box()
            assert bb.max.Z < s.H - s.T
            if bb.max.Z > lid.bounding_box().min.Z:
                assert max(abs(bb.min.X), abs(bb.max.X)) < s.L / 2 - s.BEND
        # Exact intersections for populated board candidates after broad phase.
        from itertools import combinations

        bodies = [
            (p.label, b, b.bounding_box()) for p in board.children for b in p.solids()
        ]
        for (name, a, ab), (other, b, bb) in combinations(bodies, 2):
            if any(
                min(u, v) - max(i, j) < 1e-6
                for u, v, i, j in zip(ab.max, bb.max, ab.min, bb.min)
            ):
                continue
            common = a & b
            assert not common or common.volume < 0.001, (name, other, common.volume)
