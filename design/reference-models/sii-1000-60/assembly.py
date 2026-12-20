"""Static SII-1000-60 envelope and front connections."""

import sys
from pathlib import Path
from build123d import (
    Compound,
    Cylinder,
    Part,
    Polygon,
    Pos,
    Rot,
    SlotOverall,
    Text,
    extrude,
)
from cad_khana.mechanism.assembly import Assembly
import spec as s

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psu_common import box, post, item, cap, AL, EDGE, STEEL, DARK, INK, terminal_strip

T, W, L, H = s.T, s.W, s.L, s.H
PAINT, WHITE = "#555b65", "#f2f4f6"


def tray():
    yield item("Floor", PAINT, box(0, 0, 0, L, W, T))
    yield item("Lip", PAINT, box((T - L) / 2, 0, T, T, W - 2 * T, s.PCB - T - 1.6))
    outline = Polygon(
        (-L / 2, T),
        (L / 2, T),
        (L / 2, H),
        (s.FRONT, H),
        (-L / 2, s.SLOPE_Z),
        align=None,
    )
    for sign, name in [(-1, "Right"), (1, "Left")]:
        y = sign * (W - T) / 2
        side = Pos(0, y, 0) * Rot(90, 0, 0) * extrude(outline, amount=T / 2, both=True)
        if sign == -1:
            slot = Rot(90, 0, 0) * extrude(SlotOverall(32, 2.6), amount=T, both=True)
            side = side.cut(
                *[Pos(x, y, z) * slot for x, z in s.SIDE_SLOTS],
                *[
                    Pos(x, y, z) * Rot(90, 0, 0) * Cylinder(2, T + 2)
                    for x, z in s.SIDE_HOLES
                ],
            )
        yield item(name, PAINT, side)


def hood():
    a, b, w = s.FRONT, L / 2, W - 2 * T
    lid = box((a + b) / 2, 0, H - T, b - a, w, T)
    top = extrude(SlotOverall(33, 3), amount=T + 2)
    lid = lid.cut(
        *[Pos(x, y, H - T - 1) * top for x, y in s.TOP_SLOTS],
        *[post(x, y, H - T - 1, 5, T + 2) for x, y in s.LID_HEADS],
        box(44, 0, H - 0.24, 39, 80, 1),
        box(-80, 0, H - 0.12, 15, 114, 1),
    )
    slot = Rot(0, 90, 0) * extrude(SlotOverall(27, 3.1), amount=3, both=True)
    front = box(a + T / 2, 0, s.FACE_Z, T, w, H - T - s.FACE_Z)
    yield item("Lid", PAINT, lid)
    yield item(
        "Front grille", PAINT, front.cut(*[Pos(a, y, 44) * slot for y in s.FRONT_SLOTS])
    )
    yield item("Rear", PAINT, box(b - T / 2, 0, T, T, w, H - 2 * T))
    yield item("Screws", STEEL, *[cap(x, y, H - T, 5, T) for x, y in s.LID_HEADS])
    yield item("Plate", WHITE, box(44, 0, H - 0.24, 39, 80, 0.12))

    def word(x, y, msg, size, depth=0.12):
        return (
            Pos(x, y, H - depth)
            * Rot(0, 0, -90)
            * extrude(Text(msg, size, font="Arial"), amount=depth)
        )

    yield item(
        "Model",
        INK,
        word(51, 0, "SII-1000-60", 8),
        word(36, 0, "60V    16.7A", 5),
        box(43, 0, H - 0.12, 0.5, 71, 0.12),
    )
    yield item("Stripe", PAINT, box(-80, 0, H - 0.12, 15, 114, 0.06))
    # Separate pad printing, flush to the top surface.
    marks = [
        word(-80, y, m, size, 0.06)
        for y, m, size in [
            (47, "L", 5),
            (36, "N", 5),
            (25, "PE", 4),
            (11, "V-ADJ", 3),
            (-6, "A-ADJ", 3),
            (-23, "-V", 5),
            (-44, "+V", 5),
        ]
    ]
    yield item(
        "Legend",
        WHITE,
        *marks,
        *[box(x, 0, H - 0.06, 0.4, 111, 0.06) for x in (-86, -74)],
        *[
            box(-80, y, H - 0.06, 11.6, 0.4, 0.06)
            for y in (55.3, 41.5, 30.5, 19.5, 2, -14, -33.5, -55.3)
        ],
    )


def board():
    z = s.PCB
    yield item("PCB", "#096652", box(-2, 0, z - 1.6, 232, 123, 1.6))
    yield item(
        "Spacers", STEEL, *[post(x, y, T, 6, z - 1.6 - T) for x, y in s.BOARD_HEADS]
    )
    yield item("Retainers", STEEL, *[cap(x, y, z, 5, 1.8) for x, y in s.BOARD_HEADS])
    yield item(
        "Discs",
        "#0865bc",
        *[Pos(-98, y, z + 4) * Rot(0, 90, 0) * Cylinder(4, 3) for y in (-56, 56)],
    )


def connections():
    z = s.PCB
    yield from terminal_strip(s.AC_X, s.AC, s.PITCH, z, perforated=False)
    yield item("Output pads", EDGE, *[box(-108, y, z, 16, 14, 4) for y in s.DC])
    yield item("Washers", AL, *[post(-108, y, z + 4, 11, 1.6) for y in s.DC])
    yield item("Output heads", STEEL, *[cap(-108, y, z + 5.6, 9, 5.2) for y in s.DC])
    body = box(-112, 2.5, z, 10, 32, 9)
    yield item(
        "Signal block",
        "#009470",
        body.cut(
            *[box(-115, y, z + 2, 6, 2.1, 2.5) for y in s.SIGNAL],
            *[post(-111, y, z + 6, 2.6, 4) for y in s.SIGNAL],
        ),
    )
    yield item(
        "Signal screws",
        EDGE,
        *[
            post(-111, y, z + 6, 2.4, 2) - box(-111, y, z + 7.5, 0.5, 3, 1)
            for y in s.SIGNAL
        ],
    )
    yield item("Trim blocks", "#1554bf", *[box(-102, y, z, 6, 9, 7) for y in s.TRIMS])
    yield item(
        "Adjustments",
        "#e1b258",
        *[
            post(-102, y, z + 7, 3, 1.8) - box(-102, y, z + 8, 0.6, 4, 1)
            for y in s.TRIMS
        ],
    )


def model():
    return [
        Compound(label=n, children=list(f()))
        for n, f in (
            ("Tray", tray),
            ("Hood", hood),
            ("Electronics", board),
            ("Terminal", connections),
        )
    ]


def assembly():
    groups = model()
    a = Assembly()
    for g in groups:
        a = a.with_part(g.label, Part(g.solids())).assert_solid_count(
            g.label, eq=len(g.solids())
        )
    return a.assert_no_interference_within([g.label for g in groups])
