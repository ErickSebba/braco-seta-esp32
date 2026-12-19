"""
Tampa da garra: placa que cobre as engrenagens e os pivos fixos e impede que as pecas saiam do eixo.
Coordenadas no sistema do componente 'Gripper base' (mm): x,z = plano do mecanismo, +y = lado das engrenagens.
"""
import sys, numpy as np, cadquery as cq
from scipy.spatial import ConvexHull

PIVOS = [(5.0, -25.0), (13.0, -5.0), (23.0, -5.0)]   # eixo da engrenagem livre + 2 pivos das bielas (fixos na base)
EIXO_SERVO = (31.87, -25.0)                           # engrenagem presa ao servo (so acesso ao parafuso)
Y_TOPO_MOVEIS = 15.5     # maior y de qualquer peca que se move (dedos); engrenagens/bielas vao ate 12.5
Y_PECAS = 12.5
FOLGA = 0.3
Y0, ESP = 16.5, 2.5      # placa de y=16.5 a 19.0
R_ENG = 17.0

def outline():
    pts = []
    for (cx, cz), r in [((5.0, -25.0), R_ENG), (EIXO_SERVO, R_ENG), ((13.0, -5.0), 6.5), ((23.0, -5.0), 6.5)]:
        for a in np.linspace(0, 2*np.pi, 96, endpoint=False):
            pts.append((cx + r*np.cos(a), cz + r*np.sin(a)))
    pts = np.array(pts); h = ConvexHull(pts)
    return [tuple(map(float, pts[i])) for i in h.vertices]

def build():
    # local: X = x, Y = -z, Z = y   (depois gira -90 graus em X)
    ol = [(x, -z) for x, z in outline()]
    plate = cq.Workplane("XY").polyline(ol).close().extrude(ESP).translate((0, 0, Y0))
    for (x, z) in PIVOS:
        boss = cq.Workplane("XY").circle(3.5).extrude(Y0 - (Y_PECAS + FOLGA) + 0.01).translate((x, -z, Y_PECAS + FOLGA))
        plate = plate.union(boss)
    for (x, z) in PIVOS:
        plate = plate.cut(cq.Workplane("XY").circle(1.75).extrude(30).translate((x, -z, 0)))
    x, z = EIXO_SERVO
    plate = plate.cut(cq.Workplane("XY").circle(4.0).extrude(30).translate((x, -z, 0)))
    plate = plate.edges("|Z").fillet(0.8) if False else plate
    s = plate.val().rotate((0, 0, 0), (1, 0, 0), -90)
    return cq.Workplane("XY").newObject([s])

if __name__ == "__main__":
    out = sys.argv[1]
    t = build()
    cq.exporters.export(t, f"{out}/tampa_garra.step")
    cq.exporters.export(t, f"{out}/tampa_garra.stl", tolerance=0.03, angularTolerance=0.1)
    bb = t.val().BoundingBox()
    print("tampa_garra vol cm3 %.2f bbox x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f] valid %s" % (t.val().Volume()/1000, bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax, t.val().isValid()))
