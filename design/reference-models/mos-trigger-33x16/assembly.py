"""Photo-based dual MOSFET board, assembled at the PCB underside."""

from pathlib import Path
import sys
from build123d import (
    Axis,
    Compound,
    Part,
    Pos,
    Rot,
    Text,
    chamfer,
    extrude,
    import_step,
)
from cad_khana.mechanism.assembly import Assembly
import spec as s

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psu_common import box, post, item, cap, AL, EDGE, STEEL, DARK

OUT = Path(__file__).parent / "out"
T = s.T
WHITE = "#f8f8e9"


def word(x, y, z, txt, size, angle=90, back=False):
    return (
        Pos(x, y, z)
        * Rot(0, 0, angle)
        * Rot(180 if back else 0, 0, 0)
        * extrude(Text(txt, size, font="Arial"), amount=s.INK)
    )


def board():
    lands = []
    cuts = []
    for x, y, d in s.MOUNTS + s.LOGIC + s.POWER:
        hole = post(x, y, -1, d, T + 2)
        cuts.append(hole)
        if (x, y, d) not in s.MOUNTS:
            for z in (0, T - 0.04):
                lands.append(
                    post(x, y, z, d + (0.55 if d < 1.2 else 0.95), 0.04) - hole
                )
    pcb = box(0, 0, 0, s.L, s.W, T).cut(*cuts, *lands)
    yield item("Blue solder mask", "#12386b", pcb)
    yield item("Plated lands", AL, *lands)
    silk = [
        word(-14.8, 0, T, "J1", 1, 0),
        word(-11.9, -5.75, T, "GND", 0.78, 0),
        word(-11.9, 5.45, T, "TRIG", 0.74, 0),
        word(-11.9, 6.52, T, "/PWM", 0.74, 0),
        word(-9.2, -6.8, T, "LED", 0.75, 0),
        word(-9.25, 1.55, T, "R2", 0.72, 0),
        word(-9.35, 7, T, "R1", 0.72, 0),
        word(-7.8, 7, T, "R3", 0.72, 0),
        word(-5.55, -4.1, T, "Q1", 0.75, 0),
        word(-5.55, 4.1, T, "Q2", 0.75, 0),
    ]
    for x in (-16.28, -13.4, -10.58):
        silk.append(box(x, 0, T, 0.11, 9.38, s.INK))
    for y in (-4.75, 4.75):
        silk.append(box(-13.43, y, T, 5.81, 0.12, s.INK))
    yield item("Top legend", WHITE, *silk)
    back = [
        word(-9.05, 3.25, 0, "TRIG/PWM", 1, -90, True),
        word(-9.05, -3.4, 0, "GND", 1, -90, True),
        word(0.8, -1, 0, "N-MOS", 1.3, 0, True),
    ]
    for sign, label in [(-1, "VIN"), (1, "VOUT")]:
        for x, pol in zip(s.POLES, ["-", "+"]):
            back.append(word(x, sign * 6.8, 0, label + pol, 1, 0, True))
    yield item("Bottom legend", WHITE, *back)


def chips():
    for n, y in enumerate((-s.FET_Y, s.FET_Y), 1):
        p = Pos(s.FET_X, y, T) * import_step(OUT / "dpak.step")
        body, *metal = sorted(
            p.solids(), key=lambda o: o.bounding_box().size.Z, reverse=True
        )
        yield item(f"Q{n} package", DARK, body.cut(*metal))
        yield item(f"Q{n} leads", EDGE, *metal)
        yield item(f"Q{n} mark", "#777979", word(0.5, y, T + 2.32, "D4184", 1, -90))
    for i, (x, y, a) in enumerate(
        [(-9.5, 4.55, 90), (-8.67, 0.42, 0), (-7.8, 4.55, 90)], 1
    ):
        p = Pos(x, y, T) * Rot(0, 0, a) * import_step(OUT / "resistor.step")
        p.label = f"R{i}"
        yield p
    yield item(
        "LED terminals", AL, *[box(-8.65, y, T, 1.5, 0.6, 0.6) for y in (-5.35, -2.65)]
    )
    yield item("Indicator", "#fff7c8", box(-8.65, -4, T, 1.5, 2.1, 0.8))
    yield item("Cathode stripe", "#36a569", box(-8.65, -4.7, T + 0.8, 1.5, 0.24, 0.01))


def terminal(sign):
    """Independent two-pole units facing opposite long edges."""
    mid = sum(s.POLES) / 2
    shell = box(mid, sign * 4, T, 10.16, 7.9, s.TERM_H)
    shell = chamfer(shell.edges().filter_by(Axis.X).group_by(Axis.Z)[-1], 0.83)
    cuts = [box(mid, sign * 4.5, T + 6, 0.6, 5, 5)]
    pins = []
    clamps = []
    screws = []
    for x in s.POLES:
        y = sign * 4.1
        cuts.extend(
            [
                post(x, y, T + 6, 3.85, 5),
                box(x, sign * 5.3, T + s.WIRE_H - 2, 3.85, 6, 4),
                box(x, y, T - 1, 1, 1, 3),
            ]
        )
        pins.append(box(x, y, T - s.TAIL, 0.9, 0.9, s.TAIL + 1.65))
        clamps.append(
            box(x, sign * 5, T + 1.65, 3.6, 5, 3.9)
            - box(x, sign * 5, T + 2.1, 2.8, 6, 2.65)
        )
        screws.append(cap(x, y, T + 6, 3.54, 3.3))
    yield item("Insulator", "#214cba", shell.cut(*cuts))
    yield item("Tails", STEEL, *pins)
    yield item("Cages", "#d1b585", *clamps)
    yield item("Screws", AL, *screws)


def model():
    return [
        Compound(label=n, children=list(c))
        for n, c in [
            ("PCB", board()),
            ("Switching", chips()),
            ("VIN", terminal(-1)),
            ("VOUT", terminal(1)),
        ]
    ]


def assembly():
    a = Assembly()
    groups = model()
    for g in groups:
        a = a.with_part(g.label, Part(g.solids())).assert_solid_count(
            g.label, eq=len(g.solids())
        )
    return a.assert_no_interference_within([g.label for g in groups])
