"""Execute via khana run export.py."""
from pathlib import Path
from build123d import Compound, export_step, export_stl
from assembly import model

dest = Path(__file__).resolve().parent
parts = list(model())
export_step(parts[0], dest/'board.step')
export_stl(parts[0], dest/'board.stl', tolerance=.005, angular_tolerance=.1)
export_step(Compound(children=parts, label='Core_board'), dest/'assembly.step')
