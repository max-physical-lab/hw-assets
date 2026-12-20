"""Static visual assembly. All dimensions in mm."""

import sys
from pathlib import Path
from build123d import (
    Axis,
    Compound,
    Cylinder,
    Part,
    Pos,
    Rot,
    SlotOverall,
    Text,
    extrude,
    fillet,
)
from cad_khana.mechanism.assembly import Assembly
import spec as s

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psu_common import box, post, item, cap, AL, EDGE, STEEL, DARK, INK, terminal_strip

T, W, L, H = s.T, s.W, s.L, s.H


def tray():
    floor = box(0, 0, 0, L, W, T)
    cuts = []
    for sign in [-1, 1]:
        y = sign * s.MOUNT[1] / 2
        cuts.extend(
            [
                post(-s.MOUNT[0] / 2, y, -1, s.D, T + 2),
                Pos(s.MOUNT[0] / 2, y, -1)
                * extrude(SlotOverall(s.SLOT, s.D), amount=T + 2),
                box(sign * L / 2, 0, -1, s.EAR_DEPTH * 2, W - 21, T + 2),
            ]
        )
    cuts.extend(post(x, y, -1, 5, T + 2) for x, y in s.HEADS)
    yield item("Base", AL, floor.cut(*cuts))
    for sign, name in [(-1, "Right"), (1, "Left")]:
        y = sign * (W - T) / 2
        wall = box(0, y, T, L, T, H - T)
        wall = fillet(wall.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], 1.5)
        holes = [Pos(x, y, z) * Rot(90, 0, 0) * Cylinder(2, T + 2) for x, z in s.SIDE]
        holes.extend(
            Pos(115, y, z)
            * Rot(90, 0, 0)
            * extrude(SlotOverall(6, 3.6), amount=T, both=True)
            for z in (6, 56)
        )
        if sign == -1:
            holes.append(box(0, -W / 2, 16, 82, 0.6, 32))
            yield item("Plate", "#f6f6f5", box(0, -W / 2 + 0.2, 16, 82, 0.2, 32))
            yield item(
                "Series",
                INK,
                Pos(0, -W / 2 + 0.1, 32)
                * Rot(90, 0, 0)
                * extrude(Text("MS-1000", 9, font="Arial"), amount=0.1),
                box(0, -W / 2 + 0.05, 21, 68, 0.1, 0.5),
                box(0, -W / 2 + 0.05, 42, 68, 0.1, 0.5),
            )
        yield item(name, AL, wall.cut(*holes))
    yield item("Front return", EDGE, box(-109.3, 3, T, T, 96, 5.8))
    yield item(
        "Flush heads",
        STEEL,
        *[Pos(x, y, T) * Rot(180, 0, 0) * cap(0, 0, 0, 5, T) for x, y in s.HEADS],
    )


def hood():
    a, b = s.FRONT, s.REAR
    w = W - 2 * T
    lid = box((a + b) / 2, 0, H - T, b - a, w, T)
    panel = box(a + T / 2, 0, 26, T, w, H - T - 26)
    panel = fillet(panel.edges().filter_by(Axis.X).group_by(Axis.Z)[0], 1.8)
    vents = [
        Pos(a, y, 49) * Rot(0, 90, 0) * extrude(SlotOverall(14, 3), amount=3, both=True)
        for y in s.VENTS
    ]
    yield item(
        "Vented cover",
        AL,
        lid + panel.cut(*vents) + box(b - T / 2, 0, T, T, w, H - 2 * T),
    )
    yield item("Legend backing", "#edf0f4", box(a - 0.1, 0, 28, 0.2, 107, 12))

    def word(y, z, msg, size):
        return (
            Pos(a - 0.2, y, z)
            * Rot(0, 0, -90)
            * Rot(90, 0, 0)
            * extrude(Text(msg, size, font="Arial"), amount=0.08)
        )

    yield item(
        "AC",
        "#c42b32",
        word(s.CONTACTS[0], 34, "L", 7),
        word(s.CONTACTS[1], 34, "N", 7),
    )
    g = s.CONTACTS[2]
    yield item(
        "Legends",
        INK,
        word(-45, 36, "+V", 4.4),
        word(-45, 31, "ADJ", 4),
        box(a - 0.24, g, 34, 0.08, 0.65, 3.8),
        *[box(a - 0.24, g, 33.4 - i * 1.35, 0.08, 6 - i * 1.7, 0.6) for i in range(3)],
        *[
            word(y, 34, "-V" if i < 3 else "+V", 5.8)
            for i, y in enumerate(s.CONTACTS[3:])
        ],
    )


def board():
    board = box(-6, 0, s.PCB_TOP - 1.6, 214, 117, 1.6)
    clearances = [
        post(-s.MOUNT[0] / 2, y, 6, 9, 5) for y in (-s.MOUNT[1] / 2, s.MOUNT[1] / 2)
    ]
    yield item("Board", "#096652", board.cut(*clearances))
    yield item("Spacers", STEEL, *[post(x, y, T, 5, 7.4 - T) for x, y in s.HEADS])
    yield item("Retainers", STEEL, *[cap(x, y, 9, 5, 1.5) for x, y in s.HEADS])
    yield item("Adjuster", DARK, box(-106, -44, 9, 7, 7, 3))
    yield item(
        "Trim", "#ebece9", post(-106, -44, 12, 6, 3) - box(-106, -44, 14, 4, 1, 2)
    )
    yield item("LED", "#03965e", post(-99, -42, 9, 3, 5))


def terminals():
    return terminal_strip(s.TX, s.CONTACTS, s.PITCH, s.PCB_TOP)


def model():
    return [
        Compound(label=n, children=list(f()))
        for n, f in (
            ("Tray", tray),
            ("Hood", hood),
            ("Electronics", board),
            ("Terminal", terminals),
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
