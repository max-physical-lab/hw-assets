"""Photographic layout, supplied unsoldered."""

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
    Text,
    extrude,
    fillet,
    import_step,
)
from cad_khana.mechanism.assembly import Assembly
import spec as s

OUT = Path(__file__).parent / "out"
SILVER, WHITE, BLACK = "#c5c7d1", "#f2f4ff", "#171820"


def piece(label, color, shape):
    shape.label, shape.color = label, Color(color)
    return shape


def bar(x, y, w, h, t=s.INK, z=s.T):
    return Pos(x, y, z + t / 2) * Box(w, h, t)


def disk(x, y, d, t, z):
    return Pos(x, y, z + t / 2) * Cylinder(d / 2, t)


def laminate():
    drills = [disk(x, y, s.BORE, 4, -1) for x, y, _ in s.PADS]
    drills.extend(disk(x, y, s.MOUNT_D, 4, -1) for x, y in s.MOUNTS)
    return piece("Laminate", "#173881", bar(0, 0, s.W, s.H, s.T, 0).cut(*drills))


def plating():
    pads = []
    for x, y, square in s.PADS:
        outer = (
            bar(x, y, s.LAND, s.LAND, s.METAL)
            if square
            else disk(x, y, s.LAND, s.METAL, s.T)
        )
        pads.append(outer - disk(x, y, s.BORE, 4, -1))
    return piece("Lands", SILVER, Part(pads))


def legend():
    lines = []
    for n, y, offset in s.ROWS:
        w = n * s.PITCH - 0.1
        lines.append(
            bar(offset, y, w, 2.35) - bar(offset, y, w - 0.18, 2.17, 0.1, s.T - 0.02)
        )
    for x, y, kind in s.PASSIVES:
        lines.append(bar(x, y, 1.1, 2.15) - bar(x, y, 0.96, 2, 0.1, s.T - 0.02))
    # Axes per photograph, +X points towards the mounting holes.
    lines += [
        disk(-3, 3.45, 0.64, s.INK, s.T) - disk(-3, 3.45, 0.4, 0.1, s.T - 0.02),
        bar(-3, 1.63, 0.09, 2.95),
        bar(-1.15, 3.45, 2.95, 0.09),
    ]
    for sign in [-1, 1]:
        lines += [
            Pos(-3 + sign * 0.20, 0.28)
            * Rot(0, 0, sign * -45)
            * bar(0, 0, 0.075, 0.30),
            Pos(0.2, 3.45 + sign * 0.20)
            * Rot(0, 0, sign * 45)
            * bar(0, 0, 0.075, 0.30),
        ]
    for x, y, t, h in [
        (-8.32, 0.68, "BMI270  V1.3", 1.08),
        (-3.68, 3.45, "Z", 0.8),
        (-3, -0.52, "X", 0.8),
        (0.96, 3.45, "Y", 0.8),
    ]:
        lines.append(
            Pos(x, y, s.T)
            * Rot(0, 0, -90)
            * extrude(Text(t, h, font="Arial"), amount=s.INK)
        )
    # Enlarge the decimal point for readability and the kernel volume threshold.
    shapes = [solid for obj in lines for solid in obj.solids()]
    dots = [i for i, solid in enumerate(shapes) if solid.volume < 0.001]
    assert len(dots) == 1, "Expected only the decimal point below the volume threshold"
    i = dots[0]
    c = shapes[i].bounding_box().center()
    assert c.X < -7.8 and c.Y < 0, "Expected a decimal point within the version label"
    shapes[i] = disk(c.X, c.Y, 0.19, s.INK, s.T)
    return piece("Silkscreen", WHITE, Part(shapes))


def components():
    body = bar(0, 1.1, *s.SENSOR)
    yield piece(
        "BMI270",
        BLACK,
        fillet(body.edges().filter_by(Axis.Z), 0.14)
        - disk(-1.15, 1.96, 0.22, 0.2, s.T + 0.74),
    )
    yield piece("Auxiliary", BLACK, bar(6.98, 1.35, *s.AUX))
    leads = [
        bar(x, 1.35 + side * 1.07, 0.38, 0.59, 0.22)
        for side in [-1, 1]
        for x in [6.03, 6.98, 7.93]
        if not (side == -1 and x == 6.98)
    ]
    yield piece("Leads", SILVER, Part(leads))
    chips = {
        name: import_step(OUT / f"{name}.step") for name in ("resistor", "capacitor")
    }
    for i, (x, y, kind) in enumerate(s.PASSIVES):
        chip = Pos(x, y, s.T) * Rot(0, 0, 90) * deepcopy(chips[kind])
        chip.label = f"{kind}_{i}"
        yield chip


def model():
    return [
        laminate(),
        plating(),
        legend(),
        Compound(label="Components", children=list(components())),
    ]


def assembly():
    groups = model()
    a = Assembly()
    for g in groups:
        a = a.with_part(g.label, Part(g.solids())).assert_solid_count(
            g.label, eq=1 if g.label == "Laminate" else len(g.solids())
        )
    return a.assert_no_interference_within([g.label for g in groups])
