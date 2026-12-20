"""Static visual model of MS-500 / MS-600."""

from pathlib import Path
import sys
from build123d import (
    Axis,
    Part,
    Compound,
    CenterArc,
    SlotArc,
    SlotOverall,
    Pos,
    Rot,
    Text,
    extrude,
    fillet,
)
from cad_khana.mechanism.assembly import Assembly
import spec as s

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psu_common import AL, EDGE, STEEL, DARK, INK, box, post, cap, item, terminal_strip

L, W, H, T = s.L, s.W, s.H, s.T


def feet():
    for x in (-s.EARS[0] / 2, s.EARS[0] / 2):
        for sign in (-1, 1):
            width = (s.FULL_W - W) / 2
            foot = box(x, sign * (W + width) / 2, 0, s.EAR_WIDTH, width, T)
            upright = box(x, sign * (W + T) / 2, T, s.EAR_WIDTH, T, 10)
            hole = post(x, sign * s.EARS[1] / 2, -1, s.EAR_D, T + 2)
            yield item(f"Foot {x} {sign}", EDGE, (foot + upright) - hole)


def chassis():
    floor = box(0, 0, 0, L, W, T)
    slots = [
        Pos(x, y, -1) * extrude(SlotOverall(18, 3, rotation=90), amount=T + 2)
        for x in s.SLOTS
        for y in (-47, 47)
    ]
    holes = [
        post(x, y, -1, s.BASE_D, T + 2)
        for x in (-s.BASE[0] / 2, s.BASE[0] / 2)
        for y in (-s.BASE[1] / 2, s.BASE[1] / 2)
    ]
    holes.extend(post(x, y, -1, 5, T + 2) for x, y in s.HEADS)
    yield item("Floor", AL, floor.cut(*slots, *holes))
    yield item(
        "Flush heads",
        STEEL,
        *[Pos(x, y, T) * Rot(180, 0, 0) * cap(0, 0, 0, 5, T) for x, y in s.HEADS],
    )
    yield item("Lip", EDGE, box((-L + T) / 2, 0, T, T, W - 2 * T, 4))
    for sign in (-1, 1):
        y = sign * (W - T) / 2
        wall = box(0, y, T, L, T, H - T)
        vents = [(x, 5, 6) for x in s.SLOTS] + [
            (x, 22, 24) for x in (-100, -93, -86, 2, 9)
        ]
        cuts = [
            Pos(x, y, z)
            * Rot(90, 0, 0)
            * extrude(SlotOverall(h, 3, rotation=90), amount=2, both=True)
            for x, z, h in vents
        ]
        cuts.extend(
            Pos(x, y, z) * Rot(90, 0, 0) * post(0, 0, -2, 3.5, 4)
            for x, z in [(-74, 33), (-74, 41), (74, 41), (94, 41)]
        )
        if sign == -1:
            cuts.append(box(31, y, 14, 17, 5, 8))
            yield item("Selector", DARK, box(31, y + T / 2 + 1, 13, 20, 2, 10))
        yield item("Left" if sign > 0 else "Right", AL, wall.cut(*cuts))


def cover():
    a = s.FRONT
    w = W - 2 * T
    lid = box((a + L / 2) / 2, 0, H - T, L / 2 - a, w, T)
    cuts = [
        Pos(x, y, H - 2) * extrude(SlotOverall(27, 3, rotation=90), amount=3)
        for x, y in s.VENTS
    ]
    x, y = s.FAN
    for r, d, n, angle in s.GRILLE:
        arc = extrude(SlotArc(CenterArc((0, 0), r, -angle / 2, angle), d), amount=3)
        cuts.extend(
            Pos(x, y, H - 2) * Rot(0, 0, i * 360 / n + (r < 20) * 30) * arc
            for i in range(n)
        )
    cuts.extend(post(x + i, y + j, H - 2, 3.5, 3) for i in (-4, 4) for j in (-4, 4))
    heads = [(x + i, y - i) for i in (-22, 22)]
    cuts.extend(post(u, v, H - 2, 5, 3) for u, v in heads)
    yield item("Top", AL, lid.cut(*cuts))
    yield item("Fan screws", STEEL, *[cap(u, v, H - T, 5, T) for u, v in heads])
    yield item("Front panel", AL, box(a + T / 2, 0, 26, T, w, H - T - 26))
    yield item("Rear panel", AL, box((L - T) / 2, 0, T, T, w, H - 2 * T))
    yield item("Label", "#f2f4f7", box(a - 0.1, 0, 27, 0.2, 108, 20))

    def word(v, z, msg, size):
        return (
            Pos(a - 0.2, v, z)
            * Rot(0, 0, -90)
            * Rot(90, 0, 0)
            * extrude(Text(msg, size, font="Arial"), amount=0.08)
        )

    yield item("Series", "#b92834", word(2, 42, "MS-500 / 600", 7))
    yield item(
        "Markings",
        INK,
        word(45, 36, "ADJ", 4),
        word(s.CONTACTS[1], 32, "+V", 5.6),
        word(s.CONTACTS[4], 32, "-V", 5.6),
        word(s.CONTACTS[6], 32, "PE", 4.5),
        word(s.CONTACTS[7], 32, "N", 5.5),
        word(s.CONTACTS[8], 32, "L", 5.5),
        box(a - 0.24, -8, 36.5, 0.08, 90, 0.26),
        *[box(a - 0.24, v, 27.75, 0.08, 0.25, 8.75) for v in s.DIVIDERS],
    )


def internals():
    yield item("PCB", "#126152", box(-1, 0, s.PCB_TOP - 1.6, 206, 105, 1.6))
    yield item(
        "Spacers", STEEL, *[post(x, y, T, 5, s.PCB_TOP - 1.6 - T) for x, y in s.HEADS]
    )
    yield item(
        "Adjusters", "#1559ab", *[box(s.TX, y, s.PCB_TOP, 8, 6, 7) for y in s.TRIMS]
    )
    yield item(
        "Trim screws",
        "#d3a553",
        *[
            post(s.TX, y, s.PCB_TOP + 7, 4, 1.6)
            - box(s.TX, y, s.PCB_TOP + 8, 6, 0.8, 1)
            for y in s.TRIMS
        ],
    )
    x, y = s.FAN
    frame = box(x, y, 39, 60, 60, H - T - 39) - post(x, y, 38, 55, 12)
    yield item("Fan frame", DARK, frame)
    yield item("Fan hub", INK, post(x, y, 41, 22, 7))
    yield item("Rotor", DARK, post(x, y, 39, 31, 2))
    yield item("Support", DARK, box(x, y, 38, 57, 5, 1))
    blade = extrude(SlotOverall(18, 9), amount=5)
    yield item(
        "Blades",
        "#333740",
        *[
            Pos(x, y, 41)
            * Rot(0, 0, i * 360 / 7)
            * Pos(19, 0, 0)
            * Rot(0, 0, 36)
            * blade
            for i in range(7)
        ],
    )


def model():
    return [
        Compound(label=n, children=list(parts))
        for n, parts in (
            ("Tray", chassis()),
            ("Cover", cover()),
            ("Electronics", internals()),
            (
                "Terminal",
                terminal_strip(s.TX, s.CONTACTS, s.PITCH, s.PCB_TOP, perforated=False),
            ),
            ("Feet", feet()),
        )
    ]


def assembly():
    groups = model()
    a = Assembly()
    for group in groups:
        a = a.with_part(group.label, Part(group.solids())).assert_solid_count(
            group.label, eq=len(group.solids())
        )
    return a.assert_no_interference_within([g.label for g in groups])
