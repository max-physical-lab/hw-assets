"""Millimetres. Only the 33 × 16 PCB outline is dimensioned in the listing."""

L, W, T = 33, 16, 1.6
INK = 0.065
MOUNTS = [(-15, y, 2.1) for y in (-6.5, 6.5)]
LOGIC = [(-14.8, y, 1.35) for y in (-2.54, 2.54)] + [
    (-11.9, i * 2.54, 1.05) for i in (-1.5, -0.5, 0.5, 1.5)
]
POLES = (8.7, 13.78)
POWER = [(x, y, 1.45) for x in POLES for y in (-4.1, 4.1)]
TERM_H, TAIL, WIRE_H = 10, 3, 3.6
FET_X, FET_Y = 0.05, 4.1
