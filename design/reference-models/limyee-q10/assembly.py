"""Approximate exterior. No connectors, fasteners or PCB."""
from build123d import (Axis, Circle, Color, Plane, Polygon, Pos, Rectangle,
                       RectangleRounded, SlotOverall, extrude, fillet)
from cad_khana.mechanism.assembly import Assembly
import spec as s


def outline(inset):
    return Pos(s.W/2, s.D/2) * RectangleRounded(
        s.W-2*inset, s.D-2*inset, s.R-inset)


def profile(key):
    if key in s.ROUND:
        return Circle(s.ROUND[key]/2)
    if key in s.RECT:
        return RectangleRounded(*s.RECT[key])
    if key == 'C':
        return SlotOverall(*s.TYPE_C)
    w,h,ch = s.VIDEO[key]
    x,z = w/2,h/2
    # On the rear, the viewer's upper right is the model's upper left.
    upper = [(x,z)] if key == 'DP' else [(x,z-ch),(x-ch,z)]
    return Polygon((-x,-z),(x,-z),*upper,(-x+ch,z),(-x,z-ch),align=None)


def cutters():
    for front, ports in ((True,s.FRONT),(False,s.REAR)):
        y = 0 if front else s.D
        for key, u, z in ports:
            x = u if front else s.W-u
            yield Pos(x,y,z)*extrude(Plane.XZ*profile(key),amount=2*s.WALL,both=True)
    pitch = (s.BANK_W+s.WEB)/s.SLITS
    slit = RectangleRounded(pitch-s.WEB,s.BANK_H,s.SLOT_R)
    tool = extrude(Plane.XZ*slit,amount=2*s.WALL,both=True)
    for bank in s.BANKS:
        for i in range(s.SLITS):
            x = s.W-bank + (i-(s.SLITS-1)/2)*pitch
            yield Pos(x,s.D,s.BANK_Z)*tool

    # One long cutter passes through both opposite side walls.
    a,b,lo,hi = s.SIDE_START,s.SIDE_END,s.SIDE_LOW,s.SIDE_HIGH
    mask = Pos((a+b)/2,(lo+hi)/2)*Rectangle(b-a,hi-lo)
    n = int((b-a+s.SKEW)/s.PITCH/2)
    for i in range(-n,n+1):
        u = (a+b-s.SLOT+s.SKEW)/2 + i*s.PITCH
        v = u-s.SKEW
        stripe = Polygon((u,lo),(u+s.SLOT,lo),(v+s.SLOT,hi),(v,hi),align=None)
        yield Pos(-s.WALL,0,0)*extrude(Plane.YZ*(stripe & mask),amount=s.W+2*s.WALL)


def frame():
    body = extrude(outline(0),amount=s.FRAME_H)
    body = fillet(body.edges().filter_by(Plane.XY),radius=s.EDGE)
    cavity = extrude(outline(s.WALL),amount=s.FRAME_H-s.LEDGE_T)
    top = extrude(outline(s.LEDGE),amount=s.H)
    return body.cut(cavity.fuse(top)).cut(*cutters())


def lid():
    part = extrude(outline(s.INSET),amount=s.LID)
    return Pos(0,0,s.FRAME_H)*fillet(part.edges().group_by(Axis.Z)[-1],radius=s.LID_EDGE)


def base():
    part = extrude(outline(s.WALL),amount=s.BASE)
    return fillet(part.edges().group_by(Axis.Z)[0],radius=s.BASE_EDGE)


def parts():
    for name,tint,make in [('Frame','#858589',frame), ('Lid','#232427',lid),
                           ('Base','#353639',base)]:
        item = make()
        item.label,item.color = name,Color(tint)
        yield item


def assembly():
    a = Assembly()
    for item in parts():
        a = a.with_part(item.label,item).assert_solid_count(item.label,eq=1)
    for cover in ('Lid','Base'):
        a = a.assert_no_interference('Frame',cover).assert_distance('Frame',cover,max_mm=1e-5)
    return a.assert_no_interference('Lid','Base')
