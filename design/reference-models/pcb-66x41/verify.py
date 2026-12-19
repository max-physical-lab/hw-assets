"""Check exported files against independent drawing measurements. Run with uv."""
from math import isclose, pi
from pathlib import Path
from build123d import import_step, GeomType
import trimesh

root = Path(__file__).parent
board = import_step(root / "board.step")
assert board.is_valid and len(board.solids()) == 1
assert all(abs(a-b)<1e-5 for a,b in zip(board.bounding_box().size,(66,41,1.6)))
expected = {(round(x, 4), y, 1.1) for x in [6.33+2.54*i for i in range(22)]
            for y in (1.45, 3.99, 37.01, 39.55)}
expected.update((x,y,3.2) for x in (2.95,63.05) for y in (2.95,38.05))
expected.update([(7.75,31.5,2.2),(51.06,31.5,2.2),(8,9.5,2.2),(51.06,9.5,2.2)])

def circles(shape):
    for edge in shape.edges().filter_by(GeomType.CIRCLE):
        if isclose(edge.length, 2*pi*edge.radius, abs_tol=1e-6):
            x,y,z = edge.arc_center
            yield (round(x,4),round(y,4),round(2*edge.radius,4)),round(z,4)

for part in (board, import_step(root / "assembly.step")):
    assert part.is_valid
    holes = list(circles(part))
    for z in (0,1.6):
        found = {p for p,h in holes if h==z}
        assert expected <= found, expected-found
        if part is board:
            assert found == expected, found-expected
    print(len(part.solids()), 'solids', part.bounding_box(), '96 hole rims checked on each side')
volume = (66*41 - (4-pi)*1.5**2 - sum(pi*(d/2)**2 for _,_,d in expected))*1.6
assert isclose(board.volume, volume, abs_tol=1e-5)
mesh = trimesh.load_mesh(root / "board.stl")
assert mesh.is_volume and mesh.body_count==1 and mesh.euler_number==2-2*len(expected)
assert isclose(mesh.volume, volume, rel_tol=0.001)
print('STL closed, 96 through-holes. Volume in mm³', board.volume, mesh.volume)
