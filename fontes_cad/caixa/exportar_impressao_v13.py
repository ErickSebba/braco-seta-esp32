"""STLs da v13 orientados para impressao (Z para cima, sem suporte)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
import gerar_base_v13 as G
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def save(shape, name):
    bb = shape.BoundingBox()
    shape = shape.translate(cq.Vector(-(bb.xmin+bb.xmax)/2, -(bb.ymin+bb.ymax)/2, -bb.zmin))
    cq.exporters.export(cq.Workplane("XY").newObject([shape]), f"{out}/{name}.stl", tolerance=0.03, angularTolerance=0.1)
    bb = shape.BoundingBox(); print(name, "%.1f x %.1f x %.1f mm" % (bb.xlen, bb.ylen, bb.zlen), "valido", shape.isValid())
# caixa: fundo na mesa
for mode in ("placa", "letras"):
    save(G.build_tub(mode).val(), f"caixa_v13_ufmt_{mode}_impressao")
# tampa: de cabeca para baixo (topo liso na mesa; labio, nervura e ancoras para cima)
save(G.build_lid().val().rotate(cq.Vector(0,0,0), cq.Vector(1,0,0), 180), "tampa_v13_impressao")
