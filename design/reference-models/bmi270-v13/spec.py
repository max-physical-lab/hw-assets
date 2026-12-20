"""Photographic estimates, mm. XY origin at the centre of the bottom face."""

W, H, T = 18, 15, 1.6
PITCH, BORE, LAND = 2.54, 1.05, 1.75
MOUNTS = [(-7, -5), (7, -5)]
MOUNT_D = 3.2
ROWS = [(7, 6.1, 0), (3, -5.8, 0.3)]
PADS = [
    (offset + PITCH * (i - n // 2), y, i == n - 1)
    for n, y, offset in ROWS
    for i in range(n)
]
INK, METAL = 0.05, 0.025
SENSOR = (3, 2.5, 0.8)
AUX = (2.9, 1.55, 1.1)
PASSIVES = [
    (-6.9, 1.2, "capacitor"),
    (-5.7, 1.2, "resistor"),
    (-4.5, 1.2, "capacitor"),
    (3.35, 1.2, "resistor"),
    (4.55, 1.2, "capacitor"),
    *[
        (x, -2.7, "resistor" if x < 2 else "capacitor")
        for x in (-2.4, -1.2, 0, 1.2, 2.4, 3.6, 4.8)
    ],
]
