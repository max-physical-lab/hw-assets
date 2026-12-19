"""Static assembly, use make cad for the hwparts dependency."""

from copy import deepcopy
from pathlib import Path
from build123d import (
    Axis,
    Box,
    Color,
    Compound,
    Cylinder,
    Part,
    Pos,
    Rot,
    SlotOverall,
    Torus,
    extrude,
    fillet,
    import_step,
)
from cad_khana.mechanism.assembly import Assembly
import spec as s

AL, STEEL, GOLD = "#cdd2da", "#9da5af", "#f2b747"
BLACK, GREEN, BLUE = "#20202b", "#046345", "#194aa8"
OUT = Path(__file__).parent / "out"


def piece(name, color, shape):
    shape.label, shape.color = name, Color(color)
    return shape


def slab(x, y, z, w, d, h):
    return Pos(x, y, z + h / 2) * Box(w, d, h)


def pin(x, y, z, r, h):
    return Pos(x, y, z + h / 2) * Cylinder(r, h)


def slot(length, width):
    return extrude(SlotOverall(length, width), amount=2, both=True)


def tray():
    l, w, h, t, r = s.L, s.W, s.H, s.T, s.BEND

    def channel(width, bottom, radius):
        blank = slab(0, 0, bottom, l if bottom == 0 else l + 2, width, h)
        return fillet(blank.edges().filter_by(Axis.X).group_by(Axis.Z)[0], radius)

    shell = channel(w, 0, r) - channel(w - 2 * t, t, r - t)
    tools = []
    for sign in [-1, 1]:
        loc = Pos(0, sign * (w - t) / 2, 0) * Rot(90, 0, 0)
        tools.append(loc * Pos(0, 23) * Cylinder(2.4, 4))
        for end in [-1, 1]:
            for x, z, a, b in [(34, 13, 8, 3), (23, 22, 3, 0.9)]:
                tools.append(loc * Pos(end * x, z) * slot(a, b))
            tools.append(loc * Pos(end * 27, 25) * Cylinder(2, 4))
        for z in (5, 9):
            tools.append(loc * Pos(-sign * 30, z) * slot(4, 1.4))
    return shell.cut(*tools)


def cover():
    l, h, w, t, r = s.L, s.H, s.SPAN, s.T, s.BEND

    def bent(length, top, radius):
        blank = slab(0, 0, top - 10, length, w if top == h else w + 2, 10)
        return fillet(blank.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], radius)

    blank = bent(l, h, r) - bent(l - 2 * t, h - t, r - t)
    cuts = [Pos(x, y, h) * slot(a, b) for x, y, a, b in s.VENTS]
    cuts.extend(Pos(x, y, h) * Cylinder(d / 2, 4) for x, y, d in s.ACCESS)
    cuts.append(Pos(30.5, -4, h) * Rot(0, 0, 90) * slot(13, 4))
    return blank.cut(*cuts)


def head(x, y, z, r=1.55, h=0.95):
    disk = pin(0, 0, 0, r, h)
    disk = fillet(disk.edges().group_by(Axis.Z)[-1], 0.32)
    return Pos(x, y, z) * disk.cut(
        slab(0, 0, 0.55, 2.3, 0.45, 1), slab(0, 0, 0.55, 0.45, 2.3, 1)
    )


def terminal():
    block = slab(0, 0, 0, 6.6, 10, 9.6)
    tools = []
    hardware = []
    for y in (-2.5, 2.5):
        tools += [pin(0, y, 7, 1.9, 4), slab(2, y, 1, 5, 3.9, 5)]
        hardware += [
            head(0, y, 7),
            slab(1.8, y, 1, 2.8, 3.8, 0.55),
            slab(1.8, y, 5.1, 2.8, 3.8, 0.9),
        ]
    return Compound(
        children=[
            piece("Terminal", BLUE, block.cut(*tools)),
            piece("Clamps", STEEL, Part(hardware)),
        ]
    )


def can(r=s.CAN_R, h=s.CAN_H):
    body = pin(0, 0, 0, r, h)
    body = fillet(body.edges(), 0.48) - pin(0, 0, h - 0.4, r * 0.73, 1)
    vent = pin(0, 0, h - 0.4, r * 0.73, 0.35)
    vent = vent.cut(
        *[Rot(0, 0, a) * slab(0, 0, h - 0.17, 6.6, 0.18, 1) for a in (45, -45)]
    )
    return Compound(
        children=[piece("Sleeve", "#084036", body), piece("Vent", AL, vent)]
    )


def choke():
    # Ring axis along Y. Each turn is a separate closed visual loop.
    core = Torus(s.CORE_R, s.CORE_T)
    turn = Pos(s.CORE_R, 0, 0) * Rot(90, 0, 0) * Torus(s.TURN_R, s.WIRE_R)
    copper = Part([Rot(0, 0, 360 * i / s.TURNS) * turn for i in range(s.TURNS)])
    return Rot(90, 0, 0) * Compound(
        children=[piece("Ferrite", BLACK, core), piece("Windings", "#d77638", copper)]
    )


def heat_sink():
    w, d, h = s.SINK
    back = slab(0, 1, 0, w, 2, h)
    fins = [slab(0, (d + 2) / 2, i * (h - 1) / 5, w, d - 2, 1) for i in range(6)]
    return back.fuse(*fins)


def components():
    z = s.DECK
    for i, (x, y) in enumerate(s.TERMINALS):
        term = Pos(x, y, z) * Rot(0, 0, 180 if x < 0 else 0) * terminal()
        term.label = ("Input", "Output")[i]
        yield term
    for i, (x, y) in enumerate(s.CAPS):
        cap = Pos(x, y, z) * can()
        cap.label = f"Cap{i}"
        yield cap
    yield piece("Filter", "#104034", pin(-23, 12, z, 2.25, 9))
    yield piece("Filter_top", AL, pin(-23, 12, z + 9, 1.9, 0.2))
    yield piece("Trim", BLUE, slab(30, 8, z, 5, 9.5, 9.8))
    yield piece(
        "Adjust",
        GOLD,
        pin(30.5, 11, z + 9.8, 1.1, 1.5) - slab(30.5, 11, z + 10.9, 3, 0.3, 1),
    )
    yield piece("Heatsink", AL, Pos(s.SINK_X, s.SINK_Y, z) * heat_sink())
    for i, x in enumerate(s.SWITCHES):
        yield piece(f"Power{i}", BLACK, slab(x, 4.2, z, 9.5, 4.2, 11))
        yield piece(f"Tab{i}", STEEL, slab(x, 5.7, z + 11, 9.5, 1.2, 5))
        yield piece(
            f"Insulator{i}",
            AL,
            Pos(x, 4.6, z + 13.4) * Rot(90, 0, 0) * Cylinder(2.3, 1),
        )
        yield piece(
            f"Fastener{i}",
            STEEL,
            Pos(x, 4.1, z + 13.4) * Rot(90, 0, 0) * head(0, 0, 0, 2),
        )
    coil = Pos(s.CORE_X, s.CORE_Y, z + s.CORE_R + s.TURN_R + s.WIRE_R) * choke()
    coil.label = "Inductor"
    yield coil
    yield piece("Controller", BLACK, slab(-10, -7, z, 8, 3.8, 1.8))
    yield piece(
        "Leads",
        STEEL,
        Part(
            [
                slab(-13.5 + i, -7 + j * 2.45, z, 0.42, 1.1, 0.4)
                for i in range(8)
                for j in [-1, 1]
            ]
        ),
    )
    yield piece("Input_device", BLACK, slab(-29.5, -8, z, 8.8, 9, 4.6))
    yield piece(
        "Tabs", STEEL, Part([slab(x, -14.5, z, 1, 4, 0.6) for x in (-32, -29.5, -27)])
    )
    yield piece("Shielded", BLACK, slab(-23, 7.2, z, 4.2, 4.2, 3))
    chip = import_step(OUT / "chip.step")
    for i, (x, y) in enumerate(s.PASSIVES):
        p = Pos(x, y, z) * Rot(0, 0, 90) * deepcopy(chip)
        p.label = f"R{i}"
        yield p
    for i, y in enumerate((-11, -14.5)):
        yield piece(f"Shunt{i}", BLACK, slab(7, y, z, 6.4, 3, 0.8))
        yield piece(
            f"Contacts{i}",
            STEEL,
            Part([slab(x, y, z, 0.85, 3, 0.8) for x in (3.375, 10.625)]),
        )


def model():
    z = s.DECK - s.PCB[2]
    board = slab(0, 0, z, *s.PCB).cut(
        *[pin(x, y, z - 1, 1.65, 4) for x, y in s.FIXINGS]
    )
    mounts = []
    for i, (x, y) in enumerate(s.FIXINGS):
        mounts.append(piece(f"Post{i}", STEEL, pin(x, y, s.T, 2.35, z - s.T)))
        mounts.append(
            piece(
                f"Screw{i}",
                STEEL,
                head(x, y, s.DECK, 2.2) + pin(x, y, z, 1.45, s.PCB[2]),
            )
        )
    for i, x in enumerate((-27, 27)):
        for j, sign in enumerate((-1, 1)):
            mounts.append(
                piece(
                    f"Side{i}{j}",
                    STEEL,
                    Pos(x, sign * (s.W / 2 - s.T), 25)
                    * Rot(-sign * 90, 0, 0)
                    * head(0, 0, 0, 2, s.T),
                )
            )
    return [
        piece("Tray", AL, tray()),
        Compound(label="Hardware", children=mounts),
        Compound(label="Board", children=[piece("PCB", GREEN, board), *components()]),
        piece("Lid", AL, cover()),
    ]


def assembly():
    a = Assembly()
    parts = model()
    for part in parts:
        a = a.with_part(part.label, Part(part.solids())).assert_solid_count(
            part.label, eq=len(part.solids()) if part.children else 1
        )
    return a.assert_no_interference_within([p.label for p in parts]).assert_distance(
        "Lid", "Tray", min_mm=s.GAP - 0.001
    )
