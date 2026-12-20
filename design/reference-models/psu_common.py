"""Shared visible hardware for enclosed power supplies. Dimensions in mm."""

from build123d import Axis, Box, Color, Cylinder, Part, Pos, Rot, fillet

AL, EDGE, STEEL = "#cbd1d9", "#aeb8c3", "#939ca9"
DARK, INK = "#252833", "#161922"


def box(x, y, z, a, b, h):
    return Pos(x, y, z + h / 2) * Box(a, b, h)


def post(x, y, z, d, h):
    return Pos(x, y, z + h / 2) * Cylinder(d / 2, h)


def item(label, colour, *parts):
    body = Part([q for p in parts for q in p.solids()])
    body.label = label
    body.color = Color(colour)
    return body


def cap(x, y, z, d, h):
    # Only the exposed cross-recessed head is visible.
    head = post(x, y, z, d, h)
    head = fillet(head.edges().sort_by(Axis.Z)[-1:], h * 0.35)
    tool = box(0, 0, 0, 0.74, d * 0.74, h) + box(0, 0, 0, d * 0.74, 0.74, h)
    return head - Pos(x, y, z + h * 0.6) * Rot(0, 0, 23) * tool


def terminal_strip(x, ys, pitch, z, *, perforated=True):
    """Front at -X. Specify contact centres from left (+Y) to right (-Y)."""
    mid = (ys[0] + ys[-1]) / 2
    span = len(ys) * pitch + 1
    base = box(x, mid, z, 14, span, 3)
    fins = [box(x, y + pitch / 2, z + 3, 14, 1, 10) for y in [*ys, ys[-1] - pitch]]
    yield item("Barriers", DARK, base.fuse(*fins, box(x + 6, mid, z + 3, 2, span, 10)))
    yield item("Clamps", "#c1a06c", *[box(x, y, z + 3, 10, 7.6, 1.6) for y in ys])
    yield item("Pressure plates", EDGE, *[box(x, y, z + 4.6, 8, 7.3, 1) for y in ys])
    yield item("Binding heads", STEEL, *[cap(x, y, z + 5.6, 6.8, 3.6) for y in ys])
    shield = box(x, mid, z + 13, 14, span, 1.8)
    shield = fillet(shield.edges().filter_by(Axis.Y), 0.55)
    yield item(
        "Guard",
        Color(0.69, 0.83, 0.93, 0.4),
        shield.cut(*[post(x, y, z + 12, 7.3, 4) for y in ys]) if perforated else shield,
    )
