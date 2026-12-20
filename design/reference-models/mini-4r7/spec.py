"""mm. Origin at the centre of the PCB underside. +X is output."""

L, W, T, H = 17.5, 12.0, 1.2, 4.5
# Interpret the three vertical dimensions as edge gaps and hole diameter.
D = 1.245
ROWS = (W / 2 - 1.0 - D / 2, -W / 2 + 1.27 + D / 2)
INSET = 1.55
PAD = (2.5, 2.06, 0.035)
COIL = (2.79, -0.18, 6.86, 6.85)
IC = (-3.68, 0.43, 4.94, 3.90)
PITCH = 1.27
PASSIVES = [
    ("C1206", -7.87, 0.3, 90),
    ("C0805", 7.61, 1.78, 90),
    ("C0805", 7.61, -1.35, 90),
    ("C0603", -0.52, 4.61, 90),
    ("C0603", -1.63, -4.32, 0),
    ("R0603", -4.86, -4.32, 0),
    ("R0603", -3.29, -4.52, 90),
    ("R0603", -1.63, -5.41, 0),
]
