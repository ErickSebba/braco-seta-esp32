"""
Base nova (caixa eletronica) para o braco DIY - gera STEP + STL.

Sistema local: origem no eixo do servo da cintura, na face de baixo da base.
  u = para tras (+u) / para a frente do braco (-u)   [= eixo X do modelo original]
  v = lateral                                          [= -Z do modelo original]
  w = altura                                           [= Y do modelo original]
Na saida, as pecas sao giradas/transladadas para as MESMAS coordenadas do
modelo original (Y para cima), entao encaixam direto na montagem do braco.

Todas as medidas em mm e parametrizadas aqui em cima.
"""
import sys, math
import cadquery as cq

# ---------------- referencia do modelo original (medido do .stl) ----------------
X0, Y0, Z0 = 40.9, 36.1, 92.95       # eixo do servo da cintura (x,z) e fundo da base (y)
TOP_Y = 92.1                          # topo da base original (assento da mesa giratoria)
H_TOTAL = TOP_Y - Y0                  # 56.0
FLANGE_UNDER_W = 74.1 - Y0            # face de baixo da aba do servo (w) = 38.0
HOLE_U = (-34.5, 13.7)                # furos das abas do MG996R em relacao ao eixo
HOLE_V = (-5.0, 5.0)

# ---------------- parametros da caixa ----------------
U0, U1 = -84.0, 70.0                  # limites externos em u
V0, V1 = -56.0, 56.0                  # limites externos em v
WALL, FLOOR, LID_T = 3.0, 3.0, 3.5
R_OUT = 10.0
TUB_H = H_TOTAL - LID_T               # 52.5
EAR_L, EAR_W, EAR_T, EAR_HOLE = 26.0, 18.0, 4.0, 5.5
GUSSET_H, GUSSET_L, GUSSET_T, GUSSET_DU = 13.0, 11.0, 3.0, 10.5   # reforco das orelhas

# modulos (comprimento em u, largura em v) ja com +1 mm de folga no bolso
ESP32 = (57.0, 29.5)     # DevKit 30/38 pinos (~55 x 28.5)
PCA   = (64.0, 27.0)     # PCA9685 (~62.5 x 25.4)
BUCK  = (67.0, 31.0)     # conversor tipo XL4015/LM2596 (ate ~66 x 30)
POCKET_PAD_H, LIP_H, LIP_T, LIP_LEN = 3.0, 4.0, 1.6, 9.0

POSTS = [(U0+WALL+5.0, V0+WALL+5.0), (U0+WALL+5.0, V1-WALL-5.0),
         (U1-WALL-5.0, V0+WALL+5.0), (U1-WALL-5.0, V1-WALL-5.0),
         (3.0, V0+WALL+2.5), (3.0, V1-WALL-2.5)]
POST_D, PILOT_D = 8.0, 2.6

def box(u0,u1,v0,v1,w0,w1):
    return (cq.Workplane("XY").box(u1-u0, v1-v0, w1-w0, centered=False)
            .translate((u0, v0, w0)))

def cyl(u,v,w0,w1,d):
    return cq.Workplane("XY").circle(d/2).extrude(w1-w0).translate((u,v,w0))

def rrect(u0,u1,v0,v1,r,h,w0=0.0):
    return (cq.Workplane("XY").rect(u1-u0, v1-v0).extrude(h)
            .edges("|Z").fillet(r).translate(((u0+u1)/2,(v0+v1)/2,w0)))

def pocket(u0,u1,v0,v1):
    """4 cantoneiras com calco (placa assenta no calco e e retida pelos batentes)."""
    s = cq.Workplane("XY")
    parts = []
    for cu,su in ((u0,1),(u1,-1)):
        for cv,sv in ((v0,1),(v1,-1)):
            pad_u = sorted((cu, cu+su*7.0)); pad_v = sorted((cv, cv+sv*7.0))
            parts.append(box(pad_u[0],pad_u[1],pad_v[0],pad_v[1],FLOOR-0.2,FLOOR+POCKET_PAD_H))
            lu = sorted((cu-su*LIP_T, cu)); lv = sorted((cv-sv*LIP_T, cv+sv*LIP_LEN))
            parts.append(box(lu[0],lu[1],lv[0],lv[1],FLOOR-0.2,FLOOR+POCKET_PAD_H+LIP_H))
            lu2 = sorted((cu, cu+su*LIP_LEN)); lv2 = sorted((cv-sv*LIP_T, cv))
            parts.append(box(lu2[0],lu2[1],lv2[0],lv2[1],FLOOR-0.2,FLOOR+POCKET_PAD_H+LIP_H))
    r = parts[0]
    for p in parts[1:]: r = r.union(p)
    return r

def rib(u_top0,u_top1,u_bot0,u_bot1,w0,w1,v_half=9.5):
    pts=[(u_bot0,w0),(u_bot1,w0),(u_top1,w1),(u_top0,w1)]
    return (cq.Workplane("XZ").polyline(pts).close().extrude(v_half, both=True))

# bolsos (centros de cada modulo)
ESP_U = (U1-WALL-ESP32[0], U1-WALL)                  # encostado na parede traseira (USB para fora)
ESP_V = (12.5, 12.5+ESP32[1])
BUCK_U = (-69.0, -69.0+BUCK[0]); BUCK_V = (12.5, 12.5+BUCK[1])
PCA_U = (-69.0, -69.0+PCA[0]);   PCA_V = (-12.5-PCA[1], -12.5)

def build_tub():
    tub = rrect(U0,U1,V0,V1,R_OUT,TUB_H)
    inner = rrect(U0+WALL,U1-WALL,V0+WALL,V1-WALL,R_OUT-WALL,TUB_H,w0=FLOOR)
    tub = tub.cut(inner)
    # orelhas de fixacao
    for cu in (-62.0, 48.0):
        for sv in (-1,1):
            v_in, v_out = (V1-6, V1+EAR_W) if sv>0 else (V0-EAR_W, V0+6)
            ear = box(cu-EAR_L/2,cu+EAR_L/2,v_in,v_out,0,EAR_T).edges("|Z").fillet(6.0)
            hole = cyl(cu, (V1+EAR_W-7.5) if sv>0 else (V0-EAR_W+7.5), -1, EAR_T+1, EAR_HOLE)
            tub = tub.union(ear.cut(hole))
            # maos-francesas (reforco) dos dois lados do furo: sobem ate GUSSET_H junto a parede
            for du in (-GUSSET_DU, GUSSET_DU):
                wall_v = V1 if sv > 0 else V0
                pts = [(wall_v - sv*1.0, 0.0), (wall_v + sv*GUSSET_L, 0.0), (wall_v + sv*GUSSET_L, EAR_T), (wall_v - sv*1.0, GUSSET_H)]
                g = (cq.Workplane("YZ").polyline(pts).close().extrude(GUSSET_T)
                     .translate((cu + du - GUSSET_T/2, 0, 0)))
                tub = tub.union(g)
    # nervuras do servo (apoio das abas do MG996R)
    rl = rib(-39.0,-31.5,-52.0,-31.5,FLOOR-0.2,FLANGE_UNDER_W)
    rr = rib(10.9, 19.0, 10.9, 34.0,FLOOR-0.2,FLANGE_UNDER_W)
    tub = tub.union(rl).union(rr)
    # tunel na nervura traseira para a saida dos fios do servo (fios saem em +u, w~12-17)
    tub = tub.cut(box(10.0, 40.0, -5.5, 5.5, FLOOR-0.2, 22.0))
    for hu in HOLE_U:
        for hv in HOLE_V:
            tub = tub.cut(cyl(hu,hv,FLANGE_UNDER_W-14,FLANGE_UNDER_W+0.1,PILOT_D))
    # bolsos dos modulos
    tub = tub.union(pocket(ESP_U[0],ESP_U[1],ESP_V[0],ESP_V[1]))
    tub = tub.union(pocket(BUCK_U[0],BUCK_U[1],BUCK_V[0],BUCK_V[1]))
    tub = tub.union(pocket(PCA_U[0],PCA_U[1],PCA_V[0],PCA_V[1]))
    # pinos de fixacao da tampa
    for (pu,pv) in POSTS:
        tub = tub.union(cyl(pu,pv,FLOOR-0.2,TUB_H,POST_D))
        tub = tub.cut(cyl(pu,pv,TUB_H-14,TUB_H+0.1,PILOT_D))
    # --- aberturas na parede traseira (+u): USB, jack DC, chave ---
    esp_vc = sum(ESP_V)/2
    usb_w = FLOOR+POCKET_PAD_H+1.6+1.6          # centro do USB-C (placa no calco + metade do conector)
    # grade estilo saida de ar: furo central para o plugue USB-C + 2 rasgos verticais de cada lado
    def stadium_x(vc, wc, lv, hw):              # rasgo arredondado atravessando a parede (+u)
        r = min(lv, hw)/2
        sk = cq.Workplane("YZ").center(vc, wc).slot2D(max(lv, hw), min(lv, hw), 0 if lv >= hw else 90)
        return sk.extrude(WALL+2).translate((U1-WALL-1, 0, 0))
    usbc = (cq.Workplane("YZ").center(esp_vc, usb_w).rect(14.0, 8.0).extrude(WALL+2)
            .edges("|X").fillet(2.0).translate((U1-WALL-1, 0, 0)))
    tub = tub.cut(usbc)                                                   # USB-C 14 x 8 (plugue ~12,4 x 6,5)
    for k in range(2):
        for sgn in (-1, 1):
            tub = tub.cut(stadium_x(esp_vc + sgn*(10.5 + 4.0*k), usb_w, 2.2, 9.0))
    jack = (cq.Workplane("YZ").circle(11.0/2).extrude(WALL+2).translate((U1-WALL-1,0,25.0)))
    tub = tub.cut(jack)                                                          # jack DC 5.5x2.1 (furo 11)
    sw_v = -28.0
    tub = tub.cut(box(U1-WALL-1,U1+1, sw_v-21.0/2, sw_v+21.0/2, 25.0-15.2/2, 25.0+15.2/2))  # chave KCD1 21x15,2
    # ventilacao (parede lateral +v, perto do conversor)
    for k in range(6):
        uc = -62.0 + k*10.0
        tub = tub.cut(box(uc-1.5,uc+1.5, V1-WALL-1, V1+1, 14.0, 30.0))
    for spec in LOGOS:
        tub = tub.union(logo_solid(*spec))
    return tub

# ---------------- logos em alto relevo ----------------
LOGO_H = 1.5
LOGOS = [  # (nome, largura mm, origem (u,v,w) do centro, eixo x do logo, eixo y do logo, normal para fora)
    ("ufmt", 30.0, (U0, 0.0, 27.0), (0, -1, 0), (0, 0, 1), (-1, 0, 0)),   # frente (lado da garra)
    ("seta", 110.0, (-7.0, V0, 31.0), (1, 0, 0), (0, 0, 1), (0, -1, 0)),  # lateral sem ventilacao
]

def logo_solid(name, width, origin, xd, yd, nd):
    import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import logos
    from shapely import affinity
    g = affinity.scale(logos.polys(name), width, width, origin=(0, 0))
    solids = []
    for poly in getattr(g, "geoms", [g]):
        outer = cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in list(poly.exterior.coords)[:-1]], close=True)
        inner = [cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in list(r.coords)[:-1]], close=True) for r in poly.interiors]
        f = cq.Face.makeFromWires(outer, inner)
        sol = cq.Solid.extrudeLinear(f, cq.Vector(0, 0, LOGO_H + 0.2)).translate(cq.Vector(0, 0, -0.2))
        solids.append(sol)
    comp = cq.Compound.makeCompound(solids)
    from OCP.gp import gp_Trsf
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    t = gp_Trsf()
    t.SetValues(float(xd[0]), float(yd[0]), float(nd[0]), float(origin[0]),
                float(xd[1]), float(yd[1]), float(nd[1]), float(origin[1]),
                float(xd[2]), float(yd[2]), float(nd[2]), float(origin[2]))
    shp = cq.Shape.cast(BRepBuilderAPI_Transform(comp.wrapped, t, True).Shape())
    return cq.Workplane("XY").newObject([shp])

def build_lid():
    lid = rrect(U0,U1,V0,V1,R_OUT,LID_T)
    lid = lid.cut(cyl(0,0,-1,LID_T+1,24.0))                       # passagem da ponta do servo / cubo
    # rasgo para o chicote dos servos do braco
    # fica FORA do raio da mesa giratoria (r > 48,5) e sobre o PCA9685
    slot = (cq.Workplane("XY").slot2D(24.0,10.0,0).extrude(LID_T+2).translate((-58.0,-26.0,-1)))
    lid = lid.cut(slot)
    for (pu,pv) in POSTS:
        lid = lid.cut(cyl(pu,pv,-1,LID_T+1,3.4))
        lid = lid.cut(cyl(pu,pv,LID_T-1.8,LID_T+1,6.4))
    return lid

def to_original(wp, w_offset):
    """local (u,v,w) -> original (x,y,z): y=w+Y0+w_offset, z=Z0-v, x=X0+u"""
    s = wp.val().rotate((0,0,0),(1,0,0),-90).translate((X0, Y0+w_offset, Z0))
    return cq.Workplane("XY").newObject([s])

if __name__ == "__main__":
    out = sys.argv[1]
    tub = build_tub(); lid = build_lid()
    for name, part, off in (("base_nova_caixa", tub, 0.0), ("base_nova_tampa", lid, TUB_H)):
        o = to_original(part, off)
        cq.exporters.export(o, f"{out}/{name}.step")
        cq.exporters.export(o, f"{out}/{name}.stl", tolerance=0.05, angularTolerance=0.1)
        bb = o.val().BoundingBox()
        print(name, "vol cm3=%.1f" % (o.val().Volume()/1000),
              "bbox x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]" % (bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),
              "valid", o.val().isValid())
