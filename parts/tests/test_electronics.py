import pytest
from build123d import import_step

from hwparts import electronics, make, write


@pytest.mark.parametrize("kind", ["resistor", "capacitor", "ic"])
def test_every_package_can_be_generated(kind):
    for package, params in electronics.options(kind)["packages"].items():
        result = make(kind, package=package, **params)
        assert result.ok and result.spec["package"] == package
        bounds = result.built.shape.bounding_box()
        assert bounds.min.Z == pytest.approx(0, abs=1e-6)
        assert bounds.center().X == pytest.approx(0, abs=1e-6)
        assert bounds.center().Y == pytest.approx(0, abs=1e-6)


@pytest.mark.parametrize("kind", ["resistor", "capacitor"])
def test_passive_envelope_and_terminals(kind):
    r = make(kind, package="0805", height="0.7", terminal="0.3")
    assert r.ok and r.spec["bbox_mm"] == [2., 1.25, .7]
    assert r.spec["volume_mm3"] == pytest.approx(1.75)
    assert r.spec["solids"] == 3
    assert r.built.shape.children[1].bounding_box().size.X == pytest.approx(.3)


def test_lqfp100_matches_catalog_and_roundtrips(tmp_path):
    r = make("ic", package="LQFP-100")
    assert r.ok and r.spec["bbox_mm"] == [16., 16., 1.5]
    pins = r.built.shape.children[1:]
    assert len(pins) == 100
    assert pins[0].bounding_box().center().Y == pytest.approx(6.)
    assert pins[1].bounding_box().center().Y == pytest.approx(5.5)
    assert pins[25].bounding_box().center().X == pytest.approx(-6.)
    step = write(r, tmp_path, formats=("step",))["step"]
    loaded = import_step(step)
    assert len(loaded.solids()) == 101
    assert tuple(loaded.bounding_box().size) == pytest.approx([16., 16., 1.5], abs=1e-5)


def test_custom_ic():
    r = make("ic", package="LQFP", pins="32", body=7, pitch=.8, lead=.9, height=1.4)
    assert r.ok and r.spec["bbox_mm"] == [8.8, 8.8, 1.4]
    assert r.spec["solids"] == 33


@pytest.mark.parametrize("kind,params", [
    ("resistor", {"package": "invalid"}), ("capacitor", {"terminal": .8}),
    ("capacitor", {"height": float("nan")}), ("resistor", {"length": -1}),
    ("ic", {"package": "LQFP", "pins": 99}), ("ic", {"pins": 64}),
    ("ic", {"package": "LQFP32"}), ("ic", {"lead_width": .5}),
    ("ic", {"body": 12}), ("ic", {"package": "BGA100"}),
])
def test_invalid_parameters(kind, params):
    with pytest.raises(ValueError):
        make(kind, **params)
