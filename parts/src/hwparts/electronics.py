"""Board-level envelopes, centred in XY on the seating plane (Z=0), mm.

KiCad's library generators produce detailed batches via CadQuery. Here we need
in-memory build123d shapes with arbitrary dimensions and no KiCad installation.
Reuse the catalogued KiCad LQFP-100 as a reference for the nominal envelope.
Dimensions are design assumptions, never tolerances or solder land patterns.
"""
import math
import re

from build123d import Box, Color, Compound, Face, Pos, Rot, Solid, Wire

from .core import Built, part

# Imperial code, nominal footprint length/width, assumed R/C heights, end length.
_CHIPS = {
    "0201": (.6, .3, .23, .3, .12),
    "0402": (1., .5, .35, .5, .2),
    "0603": (1.6, .8, .45, .8, .3),
    "0805": (2., 1.25, .5, 1.25, .35),
    "1206": (3.2, 1.6, .55, 1.6, .5),
    "1210": (3.2, 2.5, .55, 2.5, .5),
}
_BODIES = {48: 7., 64: 10., 100: 14., 144: 20.}
_LIMIT = "Approximate placement geometry and density only. Verify datasheet before fitting or mass analysis."


def options(part: str) -> dict:
    """Preset parameter sets, with the same keys as the generator arguments."""
    if part == "ic":
        packages = {f"LQFP{n}": dict(pins=n, body=b, pitch=.5, height=1.5,
                                    lead=1., lead_width=.22) for n, b in _BODIES.items()}
    elif part in ("resistor", "capacitor"):
        packages = {key: dict(length=x, width=y, height=r if part == "resistor" else c,
                              terminal=t) for key, (x, y, r, c, t) in _CHIPS.items()}
    else:
        raise ValueError(f"Unknown electronic component: {part}")
    return {"packages": packages, "units": "mm"}


def _positive(*values):
    if not all(math.isfinite(x) and x > 0 for x in values):
        raise ValueError("All dimensions must be finite and positive in mm")


def _chip(kind, package, height, length, width, terminal):
    defaults = options(kind)["packages"].get(package)
    if defaults is None:
        raise ValueError(f"Select an imperial package from {list(_CHIPS)}")
    x, y, z, t = (defaults[key] if v is None else v for key, v in
                  zip(("length", "width", "height", "terminal"), (length, width, height, terminal)))
    _positive(x, y, z, t)
    if 2*t >= x:
        raise ValueError("Terminals must leave a positive length for the body")
    body = Pos(0, 0, z/2) * Box(x-2*t, y, z)
    body.color = Color("black" if kind == "resistor" else "tan")
    body.label = "body"
    pieces = [body]
    for i, sign in enumerate((-1, 1), start=1):
        end = Pos(sign*(x-t)/2, 0, z/2) * Box(t, y, z)
        end.label, end.color = f"terminal_{i}", Color("silver")
        pieces.append(end)
    return Built(Compound(children=pieces, label=f"{kind}_{package}"), (x, y, z),
                 density=3.8 if kind == "resistor" else 5.,
                 info=dict(package=package, terminal_mm=t, limitations=_LIMIT,
                           basis="Nominal imperial chip sizes, estimated height and terminations"))


@part
def resistor(package: str = "0603", height: float | None = None, length: float | None = None,
             width: float | None = None, terminal: float | None = None) -> Built:
    """SMD chip resistor 電阻, imperial package 0201 0402 0603 0805 1206 1210, mm overrides."""
    return _chip("resistor", package, height, length, width, terminal)


@part
def capacitor(package: str = "0603", height: float | None = None, length: float | None = None,
              width: float | None = None, terminal: float | None = None) -> Built:
    """SMD ceramic capacitor MLCC 電容, imperial package 0201 0402 0603 0805 1206 1210, mm overrides."""
    return _chip("capacitor", package, height, length, width, terminal)


@part
def ic(package: str = "LQFP100", pins: int | None = None, body: float | None = None,
       pitch: float = .5, height: float = 1.5, lead: float = 1., lead_width: float = .22) -> Built:
    """Square IC 晶片 LQFP48 LQFP64 LQFP100 LQFP144 or LQFP with pins and body. Lead is horizontal reach."""
    match = re.fullmatch(r"LQFP(?:-?([1-9][0-9]*))?", package.upper())
    if not match:
        raise ValueError("Expected LQFP with pins or LQFP<number>")
    if match[1]:
        if pins is not None and pins != int(match[1]):
            raise ValueError("Pin count conflicts with package, use package=LQFP for custom counts")
        pins = int(match[1])
    if not isinstance(pins, int) or pins <= 0 or pins % 4:
        raise ValueError("LQFP needs a positive multiple of four pins")
    if body is None:
        body = _BODIES.get(pins)
    if body is None:
        raise ValueError("Provide body in mm for a custom LQFP")
    _positive(body, pitch, height, lead, lead_width)
    count = pins // 4
    if lead_width >= pitch or (count-1)*pitch + lead_width >= body:
        raise ValueError("Pins overlap or exceed the body edge")
    package = f"LQFP{pins}"
    block = Pos(0, 0, .55*height) * Box(body, body, .9*height)
    block.label, block.color = "body", Color("black")
    pieces = [block]
    # Reuse a single extruded gull-wing cross-section. Pin 1 is top left,
    # counting counterclockwise when viewed from above.
    profile = [(0,.55), (.3,.55), (.5,.08), (1,.08), (1,0), (.4,0), (.2,.47), (0,.47)]
    face = Face(Wire.make_polygon([(-body/2-x*lead, -lead_width/2, z*height) for x,z in profile]))
    pin = Solid.extrude(face, (0,lead_width,0))
    pin.color = Color("silver")
    for side in range(4):
        for i in range(count):
            offset = ((count-1)/2-i)*pitch
            contact = Rot(Z=side*90) * Pos(0, offset, 0) * pin
            contact.label = f"pin_{side*count+i+1}"
            pieces.append(contact)
    shape = Compound(children=pieces, label=package)
    span = body+2*lead
    return Built(shape, (span, span, height), density=2.,
                 info=dict(package=package, pins=pins, body_mm=body, pitch_mm=pitch, limitations=_LIMIT,
                           basis="ST AN5373 LQFP nominal body sizes, library:kicad-lqfp-100-14x14-p05 envelope reference, simplified leads"),
                 checks=[dict(name="pin_count", ok=len(shape.solids()) == pins+1)])
