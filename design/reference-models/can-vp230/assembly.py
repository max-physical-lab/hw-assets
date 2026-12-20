"""CAN board visual reference. No generated files on import."""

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
    Text,
    chamfer,
    extrude,
    fillet,
    import_step,
    revolve,
)
from cad_khana.mechanism.assembly import Assembly
import spec as s

OUT = Path(__file__).parent / "out"
SILVER, BLACK, WHITE = "#c6ccd5", "#1d2026", "#f8faff"


def piece(name, c, shape):
    shape.label = name
    shape.color = Color(c)
    return shape


def box(x, y, z, w, d, h):
    return Pos(x, y, z + h / 2) * Box(w, d, h)


def disk(x, y, z, d, h):
    return Pos(x, y, z + h / 2) * Cylinder(d / 2, h)


def lettering(x, y, z, word, size):
    return Pos(x, y, z) * extrude(Text(word, size, font="Arial"), amount=s.INK)


def board():
    pcb = box(0, 0, 0, s.L, s.W, s.T)
    lands = []
    holes = []
    for x, y, d in s.HOLES:
        hole = disk(x, y, -1, d, s.T + 2)
        holes.append(hole)
        for z in (0, s.T - 0.04):
            land = disk(x, y, z, d + 0.75, 0.04)
            lands.append(land - hole)
    silk = []
    for y, label in zip(s.LOGIC_Y, ["3.3V", "GND", "RX", "TX"]):
        silk.append(lettering(-9.1, y, s.T, label, 1.58))
    for sign, word, num in [(1, "CANH", "103"), (-1, "CANL", "121")]:
        silk.append(lettering(2.65, sign * 4.2, s.T, word, 1.78))
        silk.append(
            box(s.SO_X, sign * 4.26, s.T, 2.8, 1.68, s.INK)
            - box(s.SO_X, sign * 4.26, s.T - 0.1, 2.52, 1.44, 0.25)
        )
        silk.append(lettering(s.SO_X, sign * 4.26, s.T + 0.5, num, 0.60))
    silk.extend(
        [
            lettering(-6.08, -4.3, s.T, "120R", 0.91),
            disk(-6.37, 2.58, s.T, 0.45, s.INK),
            box(s.CAN_X, 0, s.T, 2.96, 5.56, s.INK)
            - box(s.CAN_X, 0, s.T - 0.1, 2.73, 5.3, 0.25),
        ]
    )
    return Compound(
        label="PCB",
        children=[
            piece("Laminate", "#1168ac", pcb.cut(*holes, *lands)),
            piece("Pads", SILVER, Part(lands)),
            piece("Legend", WHITE, Part([q for p in silk for q in p.solids()])),
        ],
    )


def bent_pin(y):
    """Revolve the square shank end through a quarter turn around the -Y axis."""
    x, a, r = s.LOGIC_X, s.POST, s.BEND_R
    start = s.T - s.TAIL
    tangent_z = s.PIN_Z - r
    vertical = box(x, y, start, a, a, tangent_z - start)
    vertical = chamfer(vertical.faces().sort_by(Axis.Z)[0].edges(), 0.15)
    axis = Axis((x - r, y, tangent_z), (0, -1, 0))
    elbow = revolve(vertical.faces().sort_by(Axis.Z)[-1], axis, 90)
    left = -s.L / 2 - s.EXT
    tip = box((x - r + left) / 2, y, s.PIN_Z - a / 2, x - r - left, a, a)
    tip = chamfer(tip.faces().sort_by(Axis.X)[0].edges(), 0.15)
    return vertical + elbow + tip


def headers():
    pins = []
    spacers = []
    for y in s.LOGIC_Y:
        pins.append(bent_pin(y))
        ins = box(s.LOGIC_X, y, s.T, 2.48, s.PITCH, s.SPACER)
        ins = chamfer(ins.edges().filter_by(Axis.Z), 0.36)
        bore = box(s.LOGIC_X, y, s.T - 0.1, s.POST, s.POST, s.SPACER + 0.2)
        spacers.append(ins - bore)
    ref = Pos(s.CAN_X, s.PITCH / 2, s.T) * import_step(OUT / "yellow.step")
    center = box(s.CAN_X, 0, s.T, 3, 5.5, 2.54)
    return Compound(
        label="Headers",
        children=[
            piece("Logic pins", SILVER, Part(pins)),
            piece("Logic housing", BLACK, Part(spacers)),
            piece("Bus housing", "#ffc600", ref & center),
            piece("Bus pins", SILVER, ref - center),
        ],
    )


def chips():
    ic = Pos(s.SO_X, 0, s.T) * import_step(OUT / "so.step")
    center = box(s.SO_X, 0, s.T - 0.2, 3.90, 5.5, 2.5)
    yield piece("SOIC8", BLACK, ic & center)
    yield piece("Gull wings", SILVER, ic - center)
    yield piece(
        "Mark",
        "#757b85",
        Pos(s.SO_X, 0, s.T + 1.75) * Rot(0, 0, -90) * lettering(0, 0, 0, "VP230", 0.82),
    )
    for i, y in enumerate([4.26, -4.26]):
        r = Pos(s.SO_X, y, s.T) * import_step(OUT / "resistor.step")
        r.label = f"R{i + 1}"
        yield r


def terminal():
    t = s.T
    shell = box(10.1, 0, t, 8, 10.16, s.TERM_H)
    shell = chamfer(shell.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], 0.82)
    cuts = [box(11, 0, t + 5.8, 4.8, 0.55, 6)]
    metal = []
    for y in (-s.BUS / 2, s.BUS / 2):
        x = s.TERMINAL_X
        cuts += [
            disk(x + 0.6, y, t + 6.2, 3.83, 5),
            disk(7.62, y, t + 6, 0.86, 6),
            box(11.9, y, t + s.WIRE_H - 1.92, 6, 3.8, 3.84),
            box(x, y, t - 1, 1, 1, 3),
        ]
        metal.append(box(x, y, t - 3, 0.88, 0.88, 4.89))
        head = disk(x + 0.6, y, t + 6.2, 3.42, 3.16)
        head = fillet(head.edges().group_by(Axis.Z)[-1], 0.18)
        slot = box(0, 0, 0, 0.55, 4, 0.65) + box(0, 0, 0, 2.6, 0.64, 0.65)
        metal.append(head - Pos(x + 0.6, y, t + 8.9) * Rot(0, 0, 36) * slot)
        frame = box(11.1, y, t + s.WIRE_H - 1.76, 4.4, 3.54, 3.52) - box(
            11.1, y, t + s.WIRE_H - 1.32, 5, 2.76, 2.64
        )
        metal.append(frame)
    return Compound(
        label="Terminal",
        children=[
            piece("Insulator", "#1960db", shell.cut(*cuts)),
            piece("Clamps", SILVER, Part(metal)),
        ],
    )


def model():
    return [
        board(),
        headers(),
        Compound(label="Electronics", children=list(chips())),
        terminal(),
    ]


def assembly():
    a = Assembly()
    groups = model()
    for g in groups:
        a = a.with_part(g.label, Part(g.solids())).assert_solid_count(
            g.label, eq=len(g.solids())
        )
    return a.assert_no_interference_within([g.label for g in groups])
