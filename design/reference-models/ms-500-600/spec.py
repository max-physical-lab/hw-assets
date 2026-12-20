"""MS-500 / MS-600. Bottom centre, terminals at -X. All dimensions in mm."""

L, W, H = 215, 115, 50
EARS = (150, 132)
BASE = (150, 50)
HEAD_PITCH = 177

# Photo estimates below
T = 1.2
EAR_WIDTH = 15
FULL_W = 144
EAR_D = 4.5
BASE_D = 4
HEADS = [(x, y) for x in (-98, -98 + HEAD_PITCH) for y in (-49, 49)] + [(-9, -6)]
SLOTS = [7 * (i - 10.5) for i in range(22)]
FRONT = -85
FAN = (61, 17)
GRILLE = [(24, 6, 6, 42), (15.8, 5, 6, 34)]
VENTS = [(-71 + 7 * i, y) for i in range(6) for y in (-24, 24)]
PITCH = 9.5
CONTACTS = [30 - i * PITCH for i in range(9)]
TX = -96
PCB_TOP = 8
TRIMS = (42, 49)
DIVIDERS = [CONTACTS[i] + PITCH / 2 for i in (0, 3, 6, 7, 8)]
