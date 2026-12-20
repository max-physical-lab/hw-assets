"""Static, coloured assembly. Import side-effect free."""

from pathlib import Path
from build123d import (
    Box,
    Color,
    Compound,
    Cylinder,
    Part,
    Pos,
    Rot,
    Text,
    extrude,
    fillet,
)
from cad_khana.mechanism.assembly import Assembly
import spec as s

OUT = Path(__file__).parent / "out"
BLACK, SILVER, WHITE = "#171820", "#c6c9cf", "#f4f2e9"


def piece(label, color, body):
    body.label, body.color = label, Color(color)
    return body


def block(x, y, z, w, d, h, r=0):
    shape = Box(w, d, h)
    if r:
        shape = fillet(shape.edges(), r)
    return Pos(x, y, z + h / 2) * shape


def board():
    pcb = block(0, 0, 0, s.L, s.W, s.T)
    pads = []
    cuts = []
    silk = []
    w, d, t = s.PAD
    for sign in (-1, 1):
        edge = sign * s.L / 2
        x = edge - sign * w / 2
        for y in s.ROWS:
            lands = [block(x, y, z, w, d, t) for z in (0, s.T - t)]
            holes = [
                Pos(u, y, s.T / 2) * Cylinder(s.D / 2, s.T + 1)
                for u in (edge, edge - sign * s.INSET)
            ]
            pads.extend(land.cut(*holes) for land in lands)
            cuts.extend(lands + holes)
            for offset in (-1, 1):
                silk.append(block(x, y + offset * (d / 2 + 0.13), s.T, w, 0.12, 0.015))
            if sign < 0 or y > 0:
                silk.append(block(x - sign * (w / 2 + 0.13), y, s.T, 0.12, d, 0.015))
    for y in (-4.76, 3.97):
        x = 5.22
        silk.append(
            Pos(x, y, s.T + 0.008) * (Cylinder(0.58, 0.016) - Cylinder(0.46, 0.04))
        )
        mark = block(x, y, s.T, 0.65, 0.12, 0.016)
        if y < 0:
            mark = mark + block(x, y, s.T, 0.12, 0.65, 0.016)
        silk.append(mark)
    return Compound(
        label="PCB",
        children=[
            piece("Mask", BLACK, pcb.cut(*cuts)),
            piece("Pads", SILVER, Part(pads)),
            piece("Silkscreen", WHITE, Part(silk)),
        ],
    )


def coil():
    x, y, w, d = s.COIL
    case = block(x, y, s.T, w, d, s.H - s.T - 0.02, 0.32)
    top = block(x, y, s.H - 0.02, w - 0.74, d - 0.74, 0.01)
    code = (
        Pos(x, y, s.H - 0.01)
        * Rot(0, 0, -90)
        * extrude(Text("4R7", 2.65, font="Arial"), amount=0.01)
    )
    feet = [
        block(x, y + sign * (d / 2 + 0.035), s.T, 3.4, 0.3, 1.45, 0.08)
        for sign in (-1, 1)
    ]
    # Folded terminals meet the side of the case.
    return Compound(
        label="Inductor",
        children=[
            piece("Case", "#b1b4be", case.cut(*feet)),
            piece("Plate", "#d0d1d2", top),
            piece("Code", BLACK, code),
            piece("Tabs", SILVER, Part(feet)),
        ],
    )


def controller():
    x, y, w, d = s.IC
    case = block(x, y, s.T + 0.12, w, d, 1.48, 0.19) - Pos(
        x + 1.86, y + 1.37, s.T + 1.59
    ) * Cylinder(0.22, 0.2)
    legs = []
    for i in range(4):
        for sign in (-1, 1):
            loc = Pos(x + (i - 1.5) * s.PITCH, y, s.T) * Rot(
                0, 0, 0 if sign > 0 else 180
            )
            root = d / 2
            leg = (
                block(0, root + 0.24, 0.60, 0.49, 0.48, 0.18)
                + block(0, root + 0.46, 0.09, 0.49, 0.2, 0.69)
                + block(0, root + 0.74, 0, 0.49, 0.76, 0.18)
            )
            legs.append(loc * leg)
    return Compound(
        label="Controller",
        children=[
            piece("Package", "#292930", case),
            piece("Leads", SILVER, Part(legs)),
        ],
    )


def components():
    from build123d import import_step

    for i, (key, x, y, a) in enumerate(s.PASSIVES):
        chip = import_step(OUT / f"{key}.step")
        for child in chip.children:
            child.color = Color(
                ("#efb627" if key[0] == "C" else BLACK)
                if child.label == "body"
                else SILVER
            )
        chip.label = f"{key}_{i}"
        yield Pos(x, y, s.T) * Rot(0, 0, a) * chip
    yield piece("Diode", BLACK, block(4.26, 5.26, s.T, 2.54, 1.32, 0.96, 0.12))
    yield piece(
        "Ends",
        SILVER,
        Part([block(x, 5.26, s.T, 0.48, 1.19, 0.41) for x in (2.75, 5.77)]),
    )


def model():
    return [
        board(),
        controller(),
        coil(),
        Compound(label="Passives", children=list(components())),
    ]


def assembly():
    parts = model()
    result = Assembly()
    for p in parts:
        result = result.with_part(p.label, Part(p.solids())).assert_solid_count(
            p.label, eq=len(p.solids())
        )
    return result.assert_no_interference_within([p.label for p in parts])
