"""mm, PCB underside centre as datum. +X terminal, +Y CANH."""

L, W, T = 28.2, 11.1, 1.6
PITCH = 2.54
BUS = 5.08
LOGIC_X = -L / 2 + 1.34
CAN_X = L / 2 - 10
TERMINAL_X = L / 2 - 3.9
LOGIC_Y = [(1.5 - i) * PITCH for i in range(4)]
HOLES = (
    [(LOGIC_X, y, 1.05) for y in LOGIC_Y]
    + [(CAN_X, k * PITCH / 2, 1.05) for k in [-1, 1]]
    + [(TERMINAL_X, k * BUS / 2, 1.45) for k in [-1, 1]]
)
SO_X = -3.26
INK = 0.05
EXT = 6.55
TAIL = 3
TERM_H = 10
WIRE_H = 3.65
# Photo estimates for the four over-mould pins
POST = 0.64
SPACER = 2.54
RISE = 0.28
BEND_R = 0.8
PIN_Z = T + SPACER + RISE + BEND_R
