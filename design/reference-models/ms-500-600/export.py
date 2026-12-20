"""khana run export.py — verify both STEP variants, including mounts."""

from itertools import combinations
from build123d import Compound, export_step, import_step
from assembly import model, post
import spec as s


def overlaps(a, b):
    return all(
        min(m, n) - max(u, v) > 1e-6 for m, n, u, v in zip(a.max, b.max, a.min, b.min)
    )


def touched(parts, tool):
    bounds = tool.bounding_box()
    return [
        name
        for name, solid, bb in parts
        if overlaps(bounds, bb) and solid.intersect(tool)
    ]


groups = model()
for suffix, width, items in [("", s.FULL_W, groups), ("-bare", s.W, groups[:-1])]:
    path = f"out/ms-500-600{suffix}.step"
    obj = Compound(label="MS-500-600", children=items)
    export_step(obj, path)
    check = import_step(path)
    print(path, check.bounding_box(), len(check.solids()), flush=True)
    assert len(check.solids()) == len(obj.solids())
    assert all(p.is_valid and p.volume > 0 for p in check.solids())
    assert (
        max(abs(a - b) for a, b in zip(check.bounding_box().size, (s.L, width, s.H)))
        < 0.001
    )
    subgroups = [
        [(p.label, q, q.bounding_box()) for p in g.children for q in p.solids()]
        for g in check.children
    ]
    solids = [element for subgroup in subgroups for element in subgroup]
    for x in (-s.BASE[0] / 2, s.BASE[0] / 2):
        for sign in (-1, 1):
            assert not touched(
                solids, post(x, sign * s.BASE[1] / 2, -1, s.BASE_D - 0.2, 5)
            )
    if not suffix:
        for x in (-s.EARS[0] / 2, s.EARS[0] / 2):
            for sign in (-1, 1):
                assert not touched(
                    solids, post(x, sign * s.EARS[1] / 2, -1, s.EAR_D - 0.2, s.H + 3)
                )
    # Check the actual STEP legend against the nine screw centres.
    lines = sorted(
        [
            bb.center().Y
            for name, _, bb in solids
            if name == "Markings" and bb.size.Z > 8
        ],
        reverse=True,
    )
    screws = [
        bb.center().Y
        for name, _, bb in solids
        if name.replace("_", " ") == "Binding heads"
    ]
    assert len(lines) == 5 and len(screws) == 9, (
        lines,
        screws,
        set(k for k, _, _ in solids),
    )
    counts = [
        sum(lo < y < hi for y in screws)
        for hi, lo in zip(lines, lines[1:] + [-s.W / 2])
    ]
    assert counts == [3, 3, 1, 1, 1], (lines, counts)
    print("Terminal groups", counts, lines, flush=True)
    for y in s.CONTACTS:
        hits = touched(solids, post(s.TX, y, s.PCB_TOP + 10, 6, s.H))
        assert hits == ["Guard"], hits
    if not suffix:
        for parts in subgroups:
            for (n, a, ab), (m, b, bb) in combinations(parts, 2):
                if not overlaps(ab, bb):
                    continue
                hit = a & b
                assert not hit or hit.volume < 1e-6, (n, m, hit.volume, ab, bb)
