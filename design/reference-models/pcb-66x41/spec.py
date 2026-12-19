"""Drawing viewed from the component side. mm, origin at lower left, z=0 underside."""
W, H = 66., 41.
CORNER_SPAN = 60.1, 35.1
ROW_SPANS = 38.1, 33.02
INNER_SPAN = 43.31
PITCH = (ROW_SPANS[0]-ROW_SPANS[1])/2
N = 22

# Inferred dimensions and registration. The bottom left inner hole is offset.
T, R = 1.6, 1.5
MOUNT_D, INNER_D, PIN_D = 3.2, 2.2, 1.1
IX, IY, LEFT_OFFSET = 7.75, 9.5, .25
CORNERS = [((W+i*CORNER_SPAN[0])/2, (H+j*CORNER_SPAN[1])/2)
           for i in (-1,1) for j in (-1,1)]
INNER = [(IX+LEFT_OFFSET,IY), (IX,H-IY), (IX+INNER_SPAN,H-IY), (IX+INNER_SPAN,IY)]
PINS = [((W+(2*i-N+1)*PITCH)/2, (H+s*span)/2)
        for span in ROW_SPANS for s in (-1,1) for i in range(N)]
DRILLS = [(CORNERS,MOUNT_D), (INNER,INNER_D), (PINS,PIN_D)]

# Approximate component envelopes, layout reconstructed from image.
PAD_D, PLATING = 1.85, .035
IC = 33.3, 20.45
IC_SIZE, IC_H, LEADS, LEAD_PITCH = 12.6, 1.45, 25, .50
LEG = 1.45, .23, .18
USB = 2.95, 20.45
SHELL = 6.3, 9., 3.3
WALL = .28
BUTTONS = [(62.15, 11.), (62.15, 29.85)]
SW_SIZE = 4.4, 3.15, 1.55
KEY_SIZE = 2.35, 1.8, .8
HEADER = 56.23, 28.35
DEBUG = 63.99, 20.45
SMDS = [(x, y) for x in (12.2,) for y in (10.9,13.65,16.4,24.9,27.55,30.3)]
SMDS += [(2.8,10.85),(2.8,30.1),(6,13.15),(6,27.9),(43.25,26.85),(43.25,20.45),
         (51.5,26.8),(52.5,28.6)]
VERTICAL = [(x, y) for x in (17.5,20,22.45) for y in (10.05,13.85)]
VERTICAL += [(22.45,y) for y in (17.7,21.55,25.45,29.35)]
VERTICAL += [(26.9,30.75),(39.15,9.65),(53.8,10.95),(55.8,10.95),(57.8,10.95)]
SMD_SIZE = 2.75, 1.38, .87
LEDS = [(2.8,8.25),(2.8,32.65)]
CANS = [(18.7,24.35,1.95,3.1),(18.75,19.55,3.4,4.25)]
MARK_D, MARK_H = .9, .025
TONGUE = 4.8, 6.3, .65
SW_LID = .17
POST, POST_H, SPACER_H = .64, 5.5, 2.5
BODY_RATIO = .62
LDO = 49.1,20.5,4.4,5.,1.6
LDO_TAB = 52.65,20.5,1.05,8.5,.45
LDO_PIN = 2.,.64,.24
CAN_H, CAN_R = 1.25, .45
