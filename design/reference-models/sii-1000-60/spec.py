"""SII-1000-60. Bottom centre, terminal end at -X. All units mm."""

L, W, H = 239, 130, 65  # user dimensioned photo

# Inferred from the two photos. Do not use as a drilling pattern.
T = 1.25
FRONT = -92
SLOPE_Z = 35
FACE_Z = 27
FRONT_SLOTS = [(i - 8) * 7 for i in range(17)]
TOP_SLOTS = [
    (x, sign * y) for sign in (-1, 1) for y in (8, 22, 36) for x in (-51, -13)
] + [(-32, sign * y) for sign in (-1, 1) for y in (15, 29)]
SIDE_SLOTS = [(x, 14 + i * 6.4) for x in (-40, 4) for i in range(7)]
SIDE_HOLES = [(x, z) for x in (-73, 101) for z in (15, 54)]
LID_HEADS = [(109, y) for y in (-48, 48)]
BOARD_HEADS = [(x, y) for x in (-112, 108) for y in (-57, 57)]
PCB = 9
AC_X, PITCH = -108, 9.5
AC = [45 - i * PITCH for i in range(3)]
SIGNAL = [16.5 - i * 3.5 for i in range(9)]
TRIMS = [14, 4]
DC = [-23, -43]
