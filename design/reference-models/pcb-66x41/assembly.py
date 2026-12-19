"""Static mechanical approximation. Run khana check assembly.py."""
from build123d import (Align, Box, Color, Compound, Cylinder, Part, Pos,
                       RectangleRounded, extrude)
from cad_khana.mechanism.assembly import Assembly
import spec as s

BASE = (Align.CENTER, Align.CENTER, Align.MIN)
GREEN, BLACK, SILVER = '#075c53', '#22282e', '#c4cbd0'
GOLD, CREAM, WHITE = '#efb54d', '#bf986d', '#f0ece2'


def board(w=s.W, h=s.H, radius=s.R, t=s.T, drills=s.DRILLS):
    blank = extrude(RectangleRounded(w,h,radius,align=Align.MIN), amount=t)
    tools = [Pos(x,y,t/2)*Cylinder(d/2,2*t) for points,d in drills for x,y in points]
    return blank.cut(*tools)


def block(size, r=0):
    w,h,z = size
    if r:
        return extrude(RectangleRounded(w,h,r), amount=z)
    return Box(w,h,z,align=BASE)


def pads(od=s.PAD_D, bore=s.PIN_D, t=s.PLATING, pins=s.PINS):
    ring = Cylinder(od/2,t,align=BASE) - Cylinder(bore/2,t*3)
    return Compound(children=[Pos(x,y)*ring for x,y in pins])


def socket(size=s.SHELL, wall=s.WALL):
    w,h,z = size
    return block(size) - Pos(-wall,0,wall)*block((w,h-2*wall,z-2*wall))


def components():
    yield 'Pads', GOLD, pads()
    x,y = s.IC
    yield 'MCU', BLACK, Pos(x,y)*block((s.IC_SIZE,s.IC_SIZE,s.IC_H),s.CAN_R)
    yield 'Index', WHITE, Pos(x-s.IC_SIZE*.41,y+s.IC_SIZE*.41,s.IC_H)*Cylinder(
        s.MARK_D/2,s.MARK_H,align=BASE)
    leads = []
    for i in range(s.LEADS):
        delta = (i-(s.LEADS-1)/2)*s.LEAD_PITCH
        for sign in (-1,1):
            off = sign*(s.IC_SIZE+s.LEG[0])/2
            leads.extend([Pos(x+off,y+delta)*block(s.LEG),
                          Pos(x+delta,y+off)*block((s.LEG[1],s.LEG[0],s.LEG[2]))])
    yield 'Leads', SILVER, Compound(children=leads)
    x,y = s.USB
    yield 'USB', SILVER, Pos(x,y)*socket()
    yield 'Insert', BLACK, Pos(x+(s.SHELL[0]-s.TONGUE[0])/2-s.WALL,y,
                               (s.SHELL[2]-s.TONGUE[2])/2)*block(s.TONGUE)
    for i,(x,y) in enumerate(s.BUTTONS):
        yield f'Switch{i}', BLACK, Pos(x,y)*block(s.SW_SIZE,s.CAN_R)
        yield f'Cap{i}', SILVER, Pos(x,y,s.SW_SIZE[2])*block((*s.SW_SIZE[:2],s.SW_LID),s.CAN_R)
        yield f'Key{i}', WHITE, Pos(x,y,s.SW_SIZE[2]+s.SW_LID)*block(s.KEY_SIZE,s.CAN_R)
    for i,((x,y),n) in enumerate(((s.HEADER,3),(s.DEBUG,4))):
        yield f'Spacer{i}', BLACK, Pos(x,y)*block((s.PITCH,n*s.PITCH,s.SPACER_H),s.CAN_R)
        yield f'Pins{i}', GOLD, Compound(children=[
            Pos(x,y+(j-(n-1)/2)*s.PITCH,s.SPACER_H)*block((s.POST,s.POST,s.POST_H))
            for j in range(n)])
    bodies, ends = [], []
    length,width,height = s.SMD_SIZE
    mid = length*s.BODY_RATIO
    for points,vertical in ((s.SMDS+s.LEDS,False),(s.VERTICAL,True)):
        for i,(x,y) in enumerate(points):
            def chip(l):
                return block((width,l,height) if vertical else (l,width,height))
            body = Pos(x,y)*chip(mid)
            if (x,y) in s.LEDS:
                yield f'LED{i}', '#ef473e' if y<s.H/2 else '#70dc94', body
            else:
                bodies.append(body)
            for sign in (-1,1):
                off = sign*(length+mid)/4
                shift = Pos(x,y+off) if vertical else Pos(x+off,y)
                ends.append(shift*chip((length-mid)/2))
    yield 'Passives', CREAM, Compound(children=bodies)
    yield 'Terminals', SILVER, Compound(children=ends)
    for i,(x,y,w,h) in enumerate(s.CANS):
        yield f'Crystal{i}', SILVER, Pos(x,y)*block((w,h,s.CAN_H),s.CAN_R)
    x,y,w,h,z = s.LDO
    yield 'Regulator', BLACK, Pos(x,y)*block((w,h,z))
    yield 'RegulatorPins', SILVER, Compound(children=[
        Pos(x-(w+s.LDO_PIN[0])/2,y+i*s.PITCH/2)*block(s.LDO_PIN) for i in (-1,0,1)])
    x,y,w,h,z = s.LDO_TAB
    yield 'Tab', SILVER, Pos(x,y)*block((w,h,z))


def model():
    pcb = board()
    pcb.label, pcb.color = 'PCB', Color(GREEN)
    yield pcb
    for name,color,geom in components():
        shape = geom.moved(Pos(0,0,s.T))
        shape.label, shape.color = name, Color(color)
        yield shape


def build_board():
    pcb,*parts = model()
    check_components(parts)
    a = Assembly().with_part('PCB',pcb).assert_solid_count('PCB',eq=1)
    population = Part([solid for part in parts for solid in part.solids()])
    return (a.with_part('Population',population)
            .assert_solid_count('Population',eq=len(population.solids()))
            .assert_no_interference('PCB','Population'))


assembly = build_board


def check_components(parts):
    """Screen solids by AABB, then measure the common volume of candidates."""
    from itertools import combinations
    bodies = [(p.label, solid, solid.bounding_box())
              for p in parts for solid in p.solids()]
    for (name, first, a), (other, second, b) in combinations(bodies, 2):
        if any(min(hi, top)-max(lo, bottom) < 1e-6
               for lo,hi,bottom,top in zip(a.min,a.max,b.min,b.max)):
            continue
        overlap = (first & second)
        if overlap and overlap.volume > .001:
            raise ValueError(f'{name} / {other}: overlap {overlap.volume} mm³ at {a}, {b}')
