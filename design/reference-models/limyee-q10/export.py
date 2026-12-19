"""Run with khana run export.py."""
from pathlib import Path
from build123d import Compound, export_step
from assembly import parts

case = Compound(children=list(parts()), label='Q10_reference')
assert case.is_valid and len(case.solids()) == 3
export_step(case, Path(__file__).with_name('Q10.step'))
