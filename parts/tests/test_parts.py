import math

import pytest

from hwparts import core, make

# Independent ISO values (not read from bd_warehouse): nut thickness m per ISO 4032.
ISO4032_M = {"M3": 2.4, "M4": 3.2, "M5": 4.7, "M6": 5.2, "M8": 6.8}


@pytest.mark.parametrize("size,m", ISO4032_M.items())
def test_nut_thickness_matches_iso4032(size, m):
    r = make("nut", size=size)
    assert r.ok and r.spec["bbox_mm"][2] == pytest.approx(m, abs=0.05)


@pytest.mark.parametrize("head,k", [("socket", 3.0), ("button", 1.65)])
def test_m3_screw_length_includes_head(head, k):
    r = make("screw", size="M3", length=10, head=head)
    assert r.ok
    assert r.spec["bbox_mm"][2] == pytest.approx(10 + r.spec["head_height_mm"], abs=0.05)
    if head == "socket":
        assert r.spec["head_height_mm"] == pytest.approx(k, abs=0.01)


def test_screw_threads_option_keeps_envelope():
    a, b = make("screw", size="M3", length=8), make("screw", size="M3", length=8, threads=True)
    assert b.ok and b.spec["bbox_mm"][2] == pytest.approx(a.spec["bbox_mm"][2], abs=0.05)


def test_screw_rejects_unknown_size_and_head():
    with pytest.raises(ValueError):
        make("screw", size="M7")
    with pytest.raises(ValueError):
        make("screw", head="nope")


def test_washer_and_heatset():
    assert make("washer", size="M4").ok
    h = make("heatset", size="M3")
    assert h.ok and h.spec["bbox_mm"][2] == pytest.approx(4.0, abs=0.1)


@pytest.mark.parametrize("des,d,D,B,mass", [("608", 8, 22, 7, 12), ("608zz", 8, 22, 7, 12), ("6001", 12, 28, 8, 22),
                                            ("6200-2RS", 10, 30, 9, 32)])
def test_bearing_dims_and_mass(des, d, D, B, mass):
    r = make("bearing", designation=des)
    assert r.ok and r.spec["bbox_mm"] == pytest.approx([D, D, B], abs=0.05)
    assert r.spec["mass_g"] == pytest.approx(mass, rel=0.35)  # catalogue mass, SKF


def test_bearing_unknown_designation():
    with pytest.raises(ValueError):
        make("bearing", designation="9999")


def test_standoff_harwin_preset():
    r = make("standoff", preset="R30-3001002")
    assert r.ok and r.spec["bbox_mm"][2] == pytest.approx(16.0, abs=0.05)
    with pytest.raises(ValueError):
        make("standoff", size="M3", flats=3.0)  # wall too thin


def test_gimbal_golden_28_to_168():
    """Same numbers the pan-tilt-gimbal README records for CD 97.25, 1:6, 28 teeth."""
    r = make("gear_pair", center_distance=97.25, ratio="1:6", input_teeth=28)
    assert r.ok and r.spec["teeth"] == [28, 168]
    assert r.spec["transverse_module"] == pytest.approx(0.992346939, abs=1e-8)
    assert r.spec["normal_module"] == pytest.approx(0.859397658, abs=1e-8)
    assert r.spec["output_phase_deg"] == pytest.approx(1.071428571, abs=1e-8)


def test_spur_pair_and_exports(tmp_path):
    r = make("gear_pair", gear_type="spur", center_distance=37, ratio="12:36", input_teeth=12, pressure_angle_deg=30)
    assert r.ok and r.spec["interference_mm3"] <= 0.01
    files = core.write(r, tmp_path)
    assert {"step", "stl", "step_input", "step_output", "json"} <= set(files)


def test_params_coerced_from_strings_and_unknown_rejected():
    assert core.coerce("screw", {"length": "12", "threads": "true"}) == {"length": 12.0, "threads": True}
    with pytest.raises(ValueError):
        core.coerce("screw", {"lenght": "12"})


def test_failed_check_blocks_export(tmp_path):
    r = make("nut", size="M3")
    r.spec["checks"].append({"name": "forced", "ok": False})
    with pytest.raises(RuntimeError):
        core.write(r, tmp_path)


def test_golden_specs_still_reproduce():
    """Committed golden/*.json were produced by `hwparts make`; geometry must not drift."""
    import json
    from pathlib import Path

    for jp in sorted((Path(__file__).parent.parent / "golden").glob("*.json")):
        g = json.loads(jp.read_text())
        r = make(g["part"], **g["params"])
        assert r.spec["volume_mm3"] == pytest.approx(g["volume_mm3"], rel=0.005), jp.name
        assert r.spec["bbox_mm"] == pytest.approx(g["bbox_mm"], abs=0.02), jp.name
