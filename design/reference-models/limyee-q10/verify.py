"""Read back STEP and compare cut edges with the two supplied reference images."""
from pathlib import Path
from itertools import combinations
from build123d import import_step, Plane, section

case = import_step(Path(__file__).with_name('Q10.step'))
parts = case.solids()
assert case.is_valid and len(parts) == 3
box = case.bounding_box()
print(box)
assert all(abs(x-y)<.001 for x,y in zip(box.size,(127.5,127.5,44.6)))
assert all(abs(x)<.001 for x in box.min)
for a,b in combinations(parts,2):
    common = a & b
    assert not common or common.volume < .001

def filled(x,y,z):
    return any(s.is_inside((x,y,z)) for s in parts)

# Reference input pixel centers. The vertical reference excludes the feet.
front = [(181,235),(274,235),(362,235),(445,226),(502,231),(549,225)]
rear = [(851,249),(935,257),(1026,257),(1136,242),(1136,295),(1239,243),(1239,281)]
for back,points in [(False,front),(True,rear)]:
    y = 126.5 if back else 1
    plane = Plane(origin=(0,y,0),x_dir=(1,0,0),z_dir=(0,-1,0))
    faces = section(case,section_by=plane).faces()
    holes = [w.bounding_box() for f in faces for w in f.inner_wires()]
    print('rear' if back else 'front',len(holes),'openings')
    for u,v in points:
        x = (1333-u)*127.5/561 if back else (u-66)*127.5/562
        z = (319-v)*44.6/202
        matches = [h for h in holes if abs(h.center().X-x)<.8 and abs(h.center().Z-z)<.8]
        assert len(matches)==1, (x,z,holes)
        if back and v==295:
            clearance = matches[0].min.Z - min(p.bounding_box().max.Z for p in parts)
            assert clearance > .99
            print("DP bottom to base top (mm)", clearance)
        for depth in (.15,1,1.9,2.5):
            assert not filled(x,127.5-depth if back else depth,z), (x,z,depth)
    if back:
        vents = [h for h in holes if h.center().Z>25]
        assert len(vents)==33
        for c in (33,63.75,94.5):
            assert sum(abs(h.center().X-c)<15 for h in vents)==11
    else:
        assert len(holes)==6
for x in (1,126.5):
    face = section(case,section_by=Plane.YZ.offset(x)).faces().sort_by(lambda f:f.area)[-1]
    slots = face.inner_wires()
    print('side',x,len(slots),'vents')
    assert len(slots)==21
    central = min(slots, key=lambda w:abs(w.bounding_box().center().Y-63.5))
    verts = central.vertices()
    assert max(v.Y for v in verts if v.Z>30) < min(v.Y for v in verts if v.Z<10)
assert filled(63,1,30) and filled(63,63,44.5) and filled(63,63,.1)
assert not filled(63,63,22)
print('Validated envelope, cavity, 3 separate solids, 13 I/O openings and vent banks.')
