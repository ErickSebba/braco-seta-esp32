import cadquery as cq, sys
sys.path.insert(0,'.')
box = cq.importers.importStep('out12c/caixa_v12_ufmt_placa.step').val()
lid = cq.importers.importStep('out12c/tampa_v12.step').val()
import montagem_v12 as M
parts = [(c.name, c.obj) for c in M.assy.children]
names=[n for n,_ in parts]
for n, s in parts:
    for nm, other in (('CAIXA', box), ('TAMPA', lid)):
        v = s.intersect(other).Volume()
        if v > 0.05: print(f'{n:45s} x {nm}: {v:.2f} mm3')
# entre partes (fios vs componentes)
for i,(n1,s1) in enumerate(parts):
    for n2,s2 in parts[i+1:]:
        if s1.BoundingBox().overlaps if False else True:
            bb1,bb2=s1.BoundingBox(),s2.BoundingBox()
            if bb1.xmax<bb2.xmin or bb2.xmax<bb1.xmin or bb1.ymax<bb2.ymin or bb2.ymax<bb1.ymin or bb1.zmax<bb2.zmin or bb2.zmax<bb1.zmin: continue
            v=s1.intersect(s2).Volume()
            if v>0.05: print(f'{n1:40s} x {n2}: {v:.2f}')
