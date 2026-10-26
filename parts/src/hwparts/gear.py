"""External spur / herringbone gear pair with correct centre distance and tooth phase.

Lifted from pan-tilt-gimbal's herringbone_gear_generator.  Contract:
* centre distance C uses transverse pitch diameters: m_t = 2C/(z1+z2);
* spur uses m_t directly, herringbone passes m_n = m_t*cos(helix) (py_gearworks converts back);
* the output gear is rotated half an output pitch (pi/z2) so tips do not face tips;
* OCC intersection volume of the two solids must stay <= 0.01 mm3.
"""

from __future__ import annotations

import math
from fractions import Fraction

from build123d import Align, Compound, Cylinder, Pos
from py_gearworks import HelicalGear, SpurGear

from .core import Built, part

MAX_INTERFERENCE_MM3 = 0.01


def parse_ratio(value: str) -> Fraction:
    """'1:6', '1/6' or '6' (= 1:6), input:output."""
    raw = value.strip()
    sep = ":" if ":" in raw else "/" if "/" in raw else None
    try:
        r = Fraction(1) / Fraction(raw) if sep is None else Fraction(raw.split(sep)[0]) / Fraction(raw.split(sep)[1])
    except (ValueError, ZeroDivisionError) as e:
        raise ValueError(f"invalid ratio {value!r}; use input:output e.g. 1:6") from e
    if r <= 0:
        raise ValueError("ratio must be positive")
    return r


def tooth_counts(ratio: Fraction, input_teeth: int | None, target: int = 20,
                 lo: int = 12, hi: int = 200) -> tuple[int, int]:
    """Feasible (z1, z2) with z1:z2 == ratio; nearest to `target` input teeth if not given."""
    a, b = ratio.numerator, ratio.denominator
    if input_teeth:
        if input_teeth < 4 or input_teeth % a:
            raise ValueError(f"input_teeth {input_teeth} incompatible with ratio {a}:{b}")
        return input_teeth, input_teeth // a * b
    ks = range(max(math.ceil(lo / a), math.ceil(lo / b)), min(hi // a, hi // b) + 1)
    if not ks:
        raise ValueError(f"ratio {a}:{b} cannot fit {lo}..{hi} teeth")
    k = min(ks, key=lambda k: (abs(k * a - target), k))
    return k * a, k * b


def _gear(kind: str, z: int, m_t: float, cx: float, phase: float, width: float, helix: float, pa: float,
          undercut: bool, hand: int):
    if kind == "spur":
        return SpurGear(number_of_teeth=z, module=m_t, height=width, center=[cx, 0, 0], angle=phase,
                        pressure_angle=pa, enable_undercut=undercut, z_anchor=0.5)
    return HelicalGear(number_of_teeth=z, module=m_t * math.cos(helix), height=width, center=[cx, 0, 0],
                       angle=phase, helix_angle=hand * helix, herringbone=True, pressure_angle=pa,
                       enable_undercut=undercut, z_anchor=0.5)


def _bore(shape, cx: float, dia: float, width: float):
    if dia <= 0:
        return shape
    return shape - Pos(cx, 0, 0) * Cylinder(dia / 2, width + 2, align=(Align.CENTER,) * 3)


@part
def gear_pair(center_distance: float = 37, ratio: str = "1:3", input_teeth: int = 0, gear_type: str = "herringbone",
              face_width: float = 10, helix_angle_deg: float = 30, pressure_angle_deg: float = 20,
              input_bore: float = 5, output_bore: float = 8) -> Built:
    """Meshing external spur or herringbone gear pair (centre distance + ratio); pair STEP plus <stem>_input / <stem>_output single-gear files."""
    if gear_type not in ("spur", "herringbone"):
        raise ValueError("gear_type must be 'spur' or 'herringbone'")
    if min(center_distance, face_width) <= 0 or not 0 < pressure_angle_deg < 45:
        raise ValueError("center_distance/face_width must be > 0 and 0 < pressure_angle < 45")
    helix = 0.0 if gear_type == "spur" else math.radians(helix_angle_deg)
    if gear_type == "herringbone" and not 0 < helix_angle_deg < 45:
        raise ValueError("herringbone helix_angle_deg must be in (0, 45)")
    z1, z2 = tooth_counts(parse_ratio(ratio), input_teeth or None)
    m_t = 2 * center_distance / (z1 + z2)
    for name, z, bore in (("input", z1, input_bore), ("output", z2, output_bore)):
        if bore >= m_t * (z - 2.4):
            raise ValueError(f"{name} bore {bore:g} too large for root diameter {m_t * (z - 2.4):.3f}")
    pa, phase, last = math.radians(pressure_angle_deg), math.pi / z2, None
    for undercut in (True, False):  # fall back only if the undercut build fails
        try:
            g1 = _gear(gear_type, z1, m_t, 0.0, 0.0, face_width, helix, pa, undercut, 1)
            g2 = _gear(gear_type, z2, m_t, center_distance, phase, face_width, helix, pa, undercut, -1)
            s1 = _bore(g1.build_part(), 0.0, input_bore, face_width)
            s2 = _bore(g2.build_part(), center_distance, output_bore, face_width)
            pitch_cd = g1.pitch_radius + g2.pitch_radius
            overlap = float((s1 & s2).volume)
            break
        except Exception as e:  # noqa: BLE001 - py_gearworks raises assorted types
            last = e
    else:
        raise RuntimeError(f"unable to build gear pair: {last}") from last
    pair = Compound([s1, s2])
    return Built(
        pair, density=1.24,  # PLA by default; scale mass_g yourself for metal
        info={"kind": "gear_pair", "gear_type": gear_type, "teeth": [z1, z2], "ratio": ratio,
              "center_distance_mm": center_distance, "transverse_module": m_t, "normal_module": m_t * math.cos(helix),
              "pitch_diameters_mm": [m_t * z1, m_t * z2], "output_phase_deg": math.degrees(phase),
              "undercut": undercut, "interference_mm3": overlap, "density_note": "PLA 1.24 g/cm3"},
        checks=[
            {"name": "pitch_centre_distance", "ok": math.isclose(pitch_cd, center_distance, abs_tol=1e-7),
             "expected": center_distance, "actual": pitch_cd},
            {"name": "no_interference", "ok": overlap <= MAX_INTERFERENCE_MM3, "volume_mm3": overlap,
             "max_mm3": MAX_INTERFERENCE_MM3},
            {"name": "gear_solids_valid", "ok": s1.is_valid and s2.is_valid},
        ],
        extras={"input": s1, "output": s2},
    )
