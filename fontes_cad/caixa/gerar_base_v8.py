"""
Base nova (caixa eletronica) v8 - gera STEP + STL da caixa, tampa e pecas dos logos.

Mudancas da v8 (sobre a v7): bolso da placa ilhada 4x6 cm no lugar do bolso do ESP
  (o ESP fica removivel em barras femea), USB-C subiu para a altura do ESP sobre a placa,
  presilha entre os bolsos removida (passa o cabo do servo da base).

Mudancas da v7 em relacao a v6:
  - chave: furo do tamanho do CORPO da chave (antes era o tamanho da moldura)
  - hastes da tampa coladas na parede, com a base em cone (45 graus) ate a parede:
    nao chegam no fundo e imprimem sem suporte
  - PCA9685 e regulador trocaram de lado (PCA no lado da ventilacao); rasgo da tampa acompanha o PCA
  - bolsos do PCA e do regulador nas medidas reais (6,3 x 2,6 cm e 5,45 x 2,45 cm)
  - P4 femea com borne: furo para o cano + berco com rasgo para abracadeira
  - trilho no fundo: presilhas que guiam os fios (chave -> regulador -> PCA, ESP -> PCA)
  - logos em peca separada: rebaixo na parede + peca para encaixar/colar
      SETA: letras soltas embutidas
      UFMT: duas versoes (placa com o logo / letras soltas)

Sistema local: u = para tras (+u) / frente (-u), v = lateral, w = altura (mm).
"""
import sys, os, math
import cadquery as cq
from OCP.gp import gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logos
from shapely import affinity
from shapely.geometry import box as sbox

# ---------------- referencia do modelo original ----------------
X0, Y0, Z0 = 40.9, 36.1, 92.95
TOP_Y = 92.1
H_TOTAL = TOP_Y - Y0
FLANGE_UNDER_W = 74.1 - Y0
HOLE_U = (-34.5, 13.7)
HOLE_V = (-5.0, 5.0)

# ---------------- parametros ----------------
U0, U1 = -84.0, 70.0
V0, V1 = -56.0, 56.0
WALL, FLOOR, LID_T = 3.0, 3.0, 3.5
R_OUT = 10.0
TUB_H = H_TOTAL - LID_T               # 52.5
EAR_L, EAR_W, EAR_T, EAR_HOLE = 26.0, 18.0, 4.0, 5.5
GUSSET_H, GUSSET_L, GUSSET_T, GUSSET_DU = 13.0, 11.0, 3.0, 10.5

# modulos (comprimento u, largura v) ja com +1 mm de folga
ESP32 = (57.0, 29.5)
PERF = (61.0, 41.0)      # placa ilhada 4 x 6 cm + folga
PCA   = (64.0, 27.0)      # medido 63 x 26
BUCK  = (55.5, 25.5)      # XL4015 medido 54,5 x 24,5
POCKET_PAD_H, LIP_H, LIP_T, LIP_LEN = 3.0, 4.0, 1.6, 9.0

# chave (furo = corpo da chave + folga). KCD1 comum: corpo 19 x 13, moldura 21 x 15
SW_W, SW_H, SW_V, SW_WC = 19.2, 13.2, -28.0, 25.0

# P4 femea com borne (adaptador): cano redondo + corpo quadrado com borne
P4_BARREL_D = 11.5        # furo na parede para o cano
P4_BODY = 14.6            # largura/altura do corpo quadrado + folga
P4_WC = 25.0              # altura do centro
P4_CRADLE_U = (42.0, 56.0)

# hastes da tampa (presas na parede, base em cone 45 graus)
POST_D, PILOT_D, PILOT_DEPTH = 9.0, 2.6, 14.0
POST_FULL = 16.0          # comprimento cilindrico abaixo do topo
_ci = R_OUT - WALL        # raio interno do canto
_k = 3.5 / math.sqrt(2)
def _corner(su, sv):
    cu = (U0 + WALL + _ci) if su < 0 else (U1 - WALL - _ci)
    cv = (V0 + WALL + _ci) if sv < 0 else (V1 - WALL - _ci)
    return (cu + su*_k, cv + sv*_k, (-su/math.sqrt(2), -sv/math.sqrt(2)))
POSTS = [_corner(-1, -1), _corner(-1, 1), _corner(1, -1), _corner(1, 1),
         (3.0, V0 + WALL + 3.5, (0.0, 1.0)), (3.0, V1 - WALL - 3.5, (0.0, -1.0))]

# logos embutidos
INLAY_D = 1.2             # profundidade do rebaixo na parede
INLAY_PROUD = 1.5         # quanto a peca fica para fora (= alto relevo antigo)
INLAY_GAP = 0.15          # folga por lado
PLATE_T = 1.2             # placa da versao "placa" (fica rente a parede)
PLATE_MARGIN = 2.5        # borda da placa em volta do logo
LOGOS = {  # nome: (largura mm, centro (u,v,w), eixo x do logo, eixo y, normal para fora)
    "ufmt": (30.0, (U0, 0.0, 27.0), (0, -1, 0), (0, 0, 1), (-1, 0, 0)),
    "seta": (110.0, (-7.0, V0, 31.0), (1, 0, 0), (0, 0, 1), (0, -1, 0)),
}

# ---------------- helpers ----------------
def box(u0,u1,v0,v1,w0,w1):
    return cq.Workplane("XY").box(u1-u0, v1-v0, w1-w0, centered=False).translate((u0, v0, w0))

def cyl(u,v,w0,w1,d):
    return cq.Workplane("XY").circle(d/2).extrude(w1-w0).translate((u,v,w0))

def rrect(u0,u1,v0,v1,r,h,w0=0.0):
    return (cq.Workplane("XY").rect(u1-u0, v1-v0).extrude(h)
            .edges("|Z").fillet(r).translate(((u0+u1)/2,(v0+v1)/2,w0)))

def pocket(u0,u1,v0,v1):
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
    return cq.Workplane("XZ").polyline(pts).close().extrude(v_half, both=True)

def wall_post(pu, pv, n):
    """Haste presa na parede: cilindro ate POST_FULL abaixo do topo e, abaixo disso,
    corte inclinado a 45 graus subindo da parede para dentro (sem suporte na impressao)."""
    R = POST_D/2
    w_b = TUB_H - POST_FULL
    c = cyl(pu, pv, w_b - 2*R - 6, TUB_H, POST_D)
    # prisma no plano (n, w): mantem w >= w_b - R + t, t = deslocamento ao longo de n
    pl = cq.Plane(origin=(pu, pv, 0), xDir=(n[0], n[1], 0), normal=(n[1], -n[0], 0))
    prof = [(R + 1, w_b + 1), (R + 1, TUB_H + 1), (-R - 8, TUB_H + 1), (-R - 8, w_b - 2*R - 8)]
    # reta w = w_b - R + t passando por t=R+1 -> w_b+1 e t=-R-8 -> w_b-2R-8 (+1 de margem)
    prism = cq.Workplane(pl).polyline(prof).close().extrude(12, both=True)
    return c.intersect(prism)

def xform(shape, origin, xd, yd, nd):
    t = gp_Trsf()
    t.SetValues(float(xd[0]), float(yd[0]), float(nd[0]), float(origin[0]),
                float(xd[1]), float(yd[1]), float(nd[1]), float(origin[1]),
                float(xd[2]), float(yd[2]), float(nd[2]), float(origin[2]))
    return cq.Shape.cast(BRepBuilderAPI_Transform(shape.wrapped, t, True).Shape())

def geom_solids(g, z0, z1):
    """poligonos shapely (plano xy) -> solidos extrudados de z0 a z1"""
    sols = []
    for poly in getattr(g, "geoms", [g]):
        if poly.is_empty: continue
        outer = cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in list(poly.exterior.coords)[:-1]], close=True)
        inner = [cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in list(r.coords)[:-1]], close=True)
                 for r in poly.interiors]
        f = cq.Face.makeFromWires(outer, inner)
        sols.append(cq.Solid.extrudeLinear(f, cq.Vector(0, 0, z1 - z0)).translate(cq.Vector(0, 0, z0)))
    return sols

def logo_geom(name):
    return affinity.scale(logos.polys(name), LOGOS[name][0], LOGOS[name][0], origin=(0, 0))

def plate_geom(name):
    minx, miny, maxx, maxy = logo_geom(name).bounds
    m = PLATE_MARGIN
    return sbox(minx-m, miny-m, maxx+m, maxy+m).buffer(-2.0).buffer(2.0)   # retangulo de cantos arredondados

def on_wall(name, local_shape):
    _, origin, xd, yd, nd = LOGOS[name]
    return cq.Workplane("XY").newObject([xform(local_shape, origin, xd, yd, nd)])

def inlay_cutter(name, mode):
    """volume a remover da parede (local: z=0 na face externa, z<0 para dentro)"""
    g = (plate_geom(name) if mode == "placa" else logo_geom(name)).buffer(INLAY_GAP, join_style=2)
    return on_wall(name, cq.Compound.makeCompound(geom_solids(g, -INLAY_D, 0.5)))

def inlay_piece_local(name, mode):
    """peca do logo no sistema local do logo (z=0 na face externa da parede)"""
    if mode == "placa":
        base = geom_solids(plate_geom(name), -INLAY_D, 0.0)
        top = geom_solids(logo_geom(name), -0.01, INLAY_PROUD)
        s = cq.Workplane("XY").newObject(base)
        s = cq.Workplane("XY").newObject([cq.Compound.makeCompound(base)]).union(
            cq.Workplane("XY").newObject([cq.Compound.makeCompound(top)]))
        return s.val()
    return cq.Compound.makeCompound(geom_solids(logo_geom(name), -INLAY_D, INLAY_PROUD))

# ---------------- posicoes ----------------
ESP_U = (4.0, 4.0+PERF[0]);  ESP_V = (10.5, 10.5+PERF[1])   # bolso da placa ilhada (livre do arredondado do canto)
ESP_VC = 27.0                                                      # centro do ESP (e do USB-C) em v
USB_W = 21.8                                                       # centro do USB-C: calco 6 + placa 1,6 + barra femea 8,5 + espacador 2,5 + PCB 1,6 + 1,6
PCA_U = (-69.0, -69.0+PCA[0]);       PCA_V = (12.5, 12.5+PCA[1])            # agora no lado +v (ventilacao)
BUCK_U = (-69.0, -69.0+BUCK[0]);     BUCK_V = (-12.5-BUCK[1], -12.5)        # agora no lado -v (logo SETA)

# trilho: presilhas (pares de pinos) ao longo dos caminhos dos fios
CLIP_GAP, CLIP_T, CLIP_L, CLIP_H = 6.0, 2.0, 5.0, 8.0
TRILHO = [  # (u, v, direcao do fio: 'u' ou 'v')
    (36.0, SW_V, 'u'), (18.0, SW_V, 'u'), (0.0, SW_V, 'u'),     # chave -> entrada do regulador
    (-77.0, -5.0, 'v'), (-77.0, 6.0, 'v'),                        # saida do regulador -> PCA (frente)
]

def clip(u, v, d):
    h = CLIP_GAP/2 + CLIP_T/2
    if d == 'u':
        return (box(u-CLIP_L/2, u+CLIP_L/2, v+h-CLIP_T/2, v+h+CLIP_T/2, FLOOR-0.2, FLOOR+CLIP_H)
                .union(box(u-CLIP_L/2, u+CLIP_L/2, v-h-CLIP_T/2, v-h+CLIP_T/2, FLOOR-0.2, FLOOR+CLIP_H)))
    return (box(u+h-CLIP_T/2, u+h+CLIP_T/2, v-CLIP_L/2, v+CLIP_L/2, FLOOR-0.2, FLOOR+CLIP_H)
            .union(box(u-h-CLIP_T/2, u-h+CLIP_T/2, v-CLIP_L/2, v+CLIP_L/2, FLOOR-0.2, FLOOR+CLIP_H)))

# ---------------- caixa ----------------
def build_tub(ufmt_mode):
    tub = rrect(U0,U1,V0,V1,R_OUT,TUB_H)
    tub = tub.cut(rrect(U0+WALL,U1-WALL,V0+WALL,V1-WALL,R_OUT-WALL,TUB_H,w0=FLOOR))
    for cu in (-62.0, 48.0):
        for sv in (-1,1):
            v_in, v_out = (V1-6, V1+EAR_W) if sv>0 else (V0-EAR_W, V0+6)
            ear = box(cu-EAR_L/2,cu+EAR_L/2,v_in,v_out,0,EAR_T).edges("|Z").fillet(6.0)
            hole = cyl(cu, (V1+EAR_W-7.5) if sv>0 else (V0-EAR_W+7.5), -1, EAR_T+1, EAR_HOLE)
            tub = tub.union(ear.cut(hole))
            for du in (-GUSSET_DU, GUSSET_DU):
                wall_v = V1 if sv > 0 else V0
                pts = [(wall_v - sv*1.0, 0.0), (wall_v + sv*GUSSET_L, 0.0), (wall_v + sv*GUSSET_L, EAR_T), (wall_v - sv*1.0, GUSSET_H)]
                g = cq.Workplane("YZ").polyline(pts).close().extrude(GUSSET_T).translate((cu + du - GUSSET_T/2, 0, 0))
                tub = tub.union(g)
    tub = tub.union(rib(-39.0,-31.5,-52.0,-31.5,FLOOR-0.2,FLANGE_UNDER_W))
    tub = tub.union(rib(10.9, 19.0, 10.9, 34.0,FLOOR-0.2,FLANGE_UNDER_W))
    tub = tub.cut(box(10.0, 40.0, -5.5, 5.5, FLOOR-0.2, 22.0))
    for hu in HOLE_U:
        for hv in HOLE_V:
            tub = tub.cut(cyl(hu,hv,FLANGE_UNDER_W-14,FLANGE_UNDER_W+0.1,PILOT_D))
    for (u0,u1),(v0,v1) in ((ESP_U,ESP_V),(PCA_U,PCA_V),(BUCK_U,BUCK_V)):
        tub = tub.union(pocket(u0,u1,v0,v1))
    for (u,v,d) in TRILHO:
        tub = tub.union(clip(u,v,d))
    # berco da P4: pedestal sob o corpo + bochechas laterais + rasgo para abracadeira
    pu0, pu1 = P4_CRADLE_U; half = P4_BODY/2; wb = P4_WC - half
    cradle = box(pu0, pu1, -half-2.4, half+2.4, FLOOR-0.2, P4_WC + 2.0)
    cradle = cradle.cut(box(pu0-1, pu1+1, -half, half, wb, P4_WC + 3.0))
    cradle = cradle.cut(box((pu0+pu1)/2-2.0, (pu0+pu1)/2+2.0, -half-3, half+3, wb-3.5, wb-1.5))   # abracadeira
    tub = tub.union(cradle)
    # hastes da tampa (presas na parede)
    for (pu,pv,n) in POSTS:
        tub = tub.union(wall_post(pu,pv,n))
        tub = tub.cut(cyl(pu,pv,TUB_H-PILOT_DEPTH,TUB_H+0.1,PILOT_D))
    # parede traseira: USB-C com rasgos, P4, chave
    esp_vc = ESP_VC
    usb_w = USB_W
    def stadium_x(vc, wc, lv, hw):
        sk = cq.Workplane("YZ").center(vc, wc).slot2D(max(lv, hw), min(lv, hw), 0 if lv >= hw else 90)
        return sk.extrude(WALL+2).translate((U1-WALL-1, 0, 0))
    tub = tub.cut(cq.Workplane("YZ").center(esp_vc, usb_w).rect(14.0, 8.0).extrude(WALL+2)
                  .edges("|X").fillet(2.0).translate((U1-WALL-1, 0, 0)))
    for k in range(2):
        for sgn in (-1, 1):
            tub = tub.cut(stadium_x(esp_vc + sgn*(10.5 + 4.0*k), usb_w, 2.2, 9.0))
    tub = tub.cut(cq.Workplane("YZ").circle(P4_BARREL_D/2).extrude(WALL+2).translate((U1-WALL-1,0,P4_WC)))
    tub = tub.cut(box(U1-WALL-1,U1+1, SW_V-SW_W/2, SW_V+SW_W/2, SW_WC-SW_H/2, SW_WC+SW_H/2))
    for k in range(6):
        uc = -62.0 + k*10.0
        tub = tub.cut(box(uc-1.5,uc+1.5, V1-WALL-1, V1+1, 14.0, 30.0))
    # rebaixos dos logos
    tub = tub.cut(inlay_cutter("seta", "letras"))
    tub = tub.cut(inlay_cutter("ufmt", ufmt_mode))
    return tub

def build_lid():
    lid = rrect(U0,U1,V0,V1,R_OUT,LID_T)
    lid = lid.cut(cyl(0,0,-1,LID_T+1,24.0))
    # rasgo do chicote, agora sobre o PCA (lado +v), fora do raio da mesa giratoria
    lid = lid.cut(cq.Workplane("XY").slot2D(24.0,10.0,0).extrude(LID_T+2).translate((-58.0, 26.0, -1)))
    for (pu,pv,_n) in POSTS:
        lid = lid.cut(cyl(pu,pv,-1,LID_T+1,3.4))
        lid = lid.cut(cyl(pu,pv,LID_T-1.8,LID_T+1,6.4))
    return lid

def to_original(shape, w_offset):
    s = shape.rotate((0,0,0),(1,0,0),-90).translate((X0, Y0+w_offset, Z0))
    return cq.Workplane("XY").newObject([s])

def export(wp, path):
    cq.exporters.export(wp, path + ".step")
    cq.exporters.export(wp, path + ".stl", tolerance=0.05, angularTolerance=0.1)
    s = wp.val(); bb = s.BoundingBox()
    print(os.path.basename(path), "vol=%.1f cm3" % (s.Volume()/1000), "valid", s.isValid(),
          "bb x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]" % (bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax))

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    # caixas (duas versoes do rebaixo da UFMT) e tampa, nas coordenadas da montagem
    for mode in ("placa", "letras"):
        export(to_original(build_tub(mode).val(), 0.0), f"{out}/caixa_v8_ufmt_{mode}")
    export(to_original(build_lid().val(), TUB_H), f"{out}/tampa_v8")
    # pecas dos logos: na posicao da montagem (para o Fusion) e deitadas para imprimir
    for name, mode in ((("seta", "letras"), ("ufmt", "placa"), ("ufmt", "letras")) if "--logos" in sys.argv else ()):
        loc = inlay_piece_local(name, mode)
        export(to_original(on_wall(name, loc).val(), 0.0), f"{out}/logo_{name}_{mode}_montado")
        flat = loc.translate(cq.Vector(0, 0, INLAY_D))          # costas no z=0 (mesa da impressora)
        cq.exporters.export(cq.Workplane("XY").newObject([flat]), f"{out}/logo_{name}_{mode}_impressao.stl",
                            tolerance=0.02, angularTolerance=0.1)
