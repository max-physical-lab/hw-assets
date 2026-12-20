"""Prepare only the hwparts presets used by this PCB."""

from pathlib import Path
from hwparts import resolve
from spec import PASSIVES

out = Path(__file__).parent / "out"
for key in sorted(set(row[0] for row in PASSIVES)):
    kind = "capacitor" if key.startswith("C") else "resistor"
    source = resolve(f"part:{kind}?package={key[1:]}")
    (out / f"{key}.step").write_bytes(Path(source).read_bytes())
