"""Independent STEP solid, envelope and overlap checks in millimetres."""

from itertools import combinations
from math import isfinite


def inspect_solids(shape, expected=None, tolerance=0.001):
    """Check imported solids. Boundary contact is allowed, overlap is not."""
    if not isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and nonnegative")
    if expected is not None and (
        len(expected) != 3 or any(not isfinite(v) or v <= 0 for v in expected)
    ):
        raise ValueError("expected size must contain three positive finite values")
    solids = shape.solids()
    if not solids:
        raise ValueError("STEP contains no solids")
    boxes = []
    for i, solid in enumerate(solids, 1):
        if not solid.is_valid or not isfinite(solid.volume) or solid.volume <= 0:
            raise ValueError(f"solid {i} is invalid or has no positive volume")
        boxes.append(solid.bounding_box())
    size = list(shape.bounding_box().size)
    if expected is not None and any(abs(a - b) > tolerance for a, b in zip(size, expected)):
        raise ValueError(f"size {size} mm differs from expected {list(expected)} mm")
    candidates = 0
    for (i, a), (j, b) in combinations(enumerate(boxes), 2):
        if not all(min(x, y) > max(u, v) for x, y, u, v in zip(a.max, b.max, a.min, b.min)):
            continue
        candidates += 1
        hit = solids[i] & solids[j]
        pieces = hit if isinstance(hit, (list, tuple)) else [hit] if hit else []
        volume = sum(s.volume for piece in pieces for s in piece.solids())
        if volume > 1e-6:
            raise ValueError(f"solids {i + 1} and {j + 1} overlap by {volume:.6g} mm³")
    return {"ok": True, "solids": len(solids), "size_mm": size,
            "pairs": len(solids) * (len(solids) - 1) // 2, "boolean_pairs": candidates}


def check_step(path, expected=None, tolerance=0.001):
    from pathlib import Path
    from build123d import import_step

    if not Path(path).is_file():
        raise ValueError(f"STEP file not found: {path}")
    return inspect_solids(import_step(path), expected, tolerance)
