"""Millimetres. X right, Y back, Z up. The front left bottom is (0,0,0)."""
# Only these three dimensions are called out in the reference views.
W, D, H = 127.5, 127.5, 44.6

# Estimated shell section. The ledge supports the slightly inset lid.
R, WALL, LID, BASE = 10., 2., 2.3, 1.4
INSET, LEDGE, LEDGE_T = 2.5, 4., 1.3
EDGE, LID_EDGE, BASE_EDGE = .55, .6, .25
FRAME_H = H - LID

# Positions are read from each face looking inward, measured from its left.
# Profile key, horizontal centre, height.
FRONT = [('A',26,18.6), ('A',47,18.6), ('C',67.3,18.6),
         ('Audio',85.9,20.5), ('Power',98.7,19.5), ('Reset',109.6,20.7)]
REAR = [('DC',18,15.5), ('LAN',37,13.7), ('LAN',57.8,13.7),
        ('HDMI',82.7,17.1), ('DP',82.7,5.3), ('A',106,16.8), ('A',106,8.6)]
ROUND = dict(Audio=6.5, Power=10.5, Reset=1.6, DC=8.)
RECT = dict(A=(14.,6.8,.7), LAN=(15.6,12.,.5))
TYPE_C = 10.8,5.4
VIDEO = dict(HDMI=(15.,5.6,2.), DP=(17.,5.8,2.1))
BANKS = 33.,63.75,94.5
BANK_Z, BANK_W, BANK_H = 30.7,29.,10.
SLITS, WEB, SLOT_R = 11, .9, .45
SIDE_START, SIDE_END, SIDE_LOW, SIDE_HIGH = 14.,113.,8.,36.
PITCH, SLOT, SKEW = 5.3,2.6,16.
