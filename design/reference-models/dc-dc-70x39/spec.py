"""mm, bottom centre datum. Only L,W,H are dimensioned on the photo."""

L, W, H = 70, 39, 30
T, BEND = 0.8, 1.5
GAP = 0.15
SPAN = W - 2 * (T + GAP)
PCB = (68, 36, 1.6)
DECK = 7.8
FIXINGS = ((-29, -1), (26, -1))
VENTS = [(x, y, 18.5, 2) for x in (-13, 13) for y in (-10, -5, 0, 5, 10)]
ACCESS = [
    (-30.5, 11, 6.4),
    (-30.5, 2, 4),
    (-30.5, -4, 4),
    (-30.5, -10, 4),
    (30.5, 11, 6.4),
    (22, 5, 4),
]
TERMINALS = [(-30.5, 11), (30.5, -10)]
CAPS = [(x, y) for x in (-20, 18.5) for y in (-11, -0.4)]
CAN_R, CAN_H = 4.85, 19
SINK_X, SINK_Y = 1.6, 6.3
SINK = (44, 10, 20.5)
SWITCHES = [-6, 9]
CORE_X, CORE_Y, CORE_R, CORE_T = 1.5, -5, 6.1, 3.25
TURN_R, WIRE_R, TURNS = 3.8, 0.47, 14
PASSIVES = [(-14 + i * 1.55, -14) for i in range(9)] + [
    (-13 + i * 1.6, -2) for i in range(6)
]
