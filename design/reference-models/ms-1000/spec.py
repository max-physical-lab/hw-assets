"""MS-1000, mm. Bottom centre, terminal end at -X."""

L, W, H = 238, 125, 65
MOUNT = (230, 111)
FIXINGS = (187, 109)
OFFSET = 52  # from top edge of the underside photograph

# Inferred from the photographs, not a drilling template
T = 1.4
FRONT, REAR = -97, 109
EAR_DEPTH, D, SLOT = 9, 3.6, 6.2
FIRST = -107
HEADS = [
    (x, y)
    for x in (FIRST, FIRST + FIXINGS[0])
    for y in (-FIXINGS[1] / 2, FIXINGS[1] / 2)
] + [(-21, OFFSET - W / 2)]
SIDE = [(-89, 31), (89, 15), (89, 46), (52, 24), (-109, 55)]
VENTS = [(i - 7.5) * 6 for i in range(16)]
PITCH = 9.5
CONTACTS = [43 - i * PITCH for i in range(9)]
TX = -106
PCB_TOP = 9
