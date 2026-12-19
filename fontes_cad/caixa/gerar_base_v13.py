"""
Base nova (caixa eletronica) v13 - gera STEP + STL da caixa, tampa e pecas dos logos.

Mudancas da v13: placa ilhada 5 x 7 cm (caixa cresceu 9 mm para tras e 18 mm na largura, simetrica:
  163 x 130 mm), medidas reais conferidas: PCA9685 62,5 x 25,4 (Adafruit), XL4015 54 x 23 (furos M3 a
  ~8 mm das pontas), chave KCD1 padrao (moldura 21 x 15, furo 19,2 x 13), jack P4 de painel (rosca ~10 mm,
  furo 11). Orelhas recentradas; logo SETA centralizado na lateral.

Mudancas da v12 (medidas reais): PCA 59 x 22 mm e XL4015 51 x 21 mm (bolsos refeitos, PCA girado
  para os canais 0-3 ficarem perto do rasgo da tampa, sem batente no lado dos pinos em angulo),
  XL4015 preso pelos 2 furos em diagonal (com colunas), P4 de painel com rosca (sem berco),
  chave KCD1-102 (3 terminais).

Mudancas da v11 (sobre a v10): volta o regulador XL4015 no lado -v (logo SETA), parafusado;
  trilho do fundo encurtado (o regulador ocupa o lado -v), ventilacao na tampa sobre o regulador.
  ATENCAO: o XL4015 e step-down - a fonte precisa ter pelo menos ~2 V a mais que a saida (12 V para 6 V).

Mudancas da v10 (revisao tecnica). MEDIDAS MARCADAS "[MEDIR]" SAO ESTIMATIVAS - trocar pelos valores reais:
  - chave: parede rebaixada por dentro para a espessura de painel da chave (trava de pressao)
  - PCA e placa ilhada parafusados (furo-guia nos calcos, nos furos das placas)
  - ESP deslocado para longe dos parafusos da placa ilhada; USB-C oval na vertical (folga de altura)
  - hastes da tampa: entram 2,5 mm na parede e recebem inserto M3 a quente
  - batente atras do corpo da P4 (o plugue nao empurra o adaptador para dentro)
  - canaletas calculadas pelo diametro externo do fio
  - tampa 5 mm com labio de encaixe, nervura circular, rebaixo para anel de PTFE sob a mesa
    giratoria, rasgo dos cabos chanfrado e 2 ancoras de abracadeira para os cabos dos servos

Mudancas da v9 (sobre a v8): sem o regulador (fonte de 6 V 5 A direta), trilho com
  canaletas de encaixe (os fios entram por pressao e ficam presos pelas abas), hastes da
  tampa com a base em cone obliquo (sem suporte).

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
U0, U1 = -84.0, 79.0
V0, V1 = -65.0, 65.0
WALL, FLOOR, LID_T = 3.0, 3.0, 5.0
R_OUT = 10.0
TUB_H = H_TOTAL - LID_T               # 51.0 (tampa mais grossa, topo da tampa no mesmo lugar)
EAR_L, EAR_W, EAR_T, EAR_HOLE = 26.0, 18.0, 4.0, 5.5
GUSSET_H, GUSSET_L, GUSSET_T, GUSSET_DU = 13.0, 11.0, 3.0, 10.5

# modulos (comprimento u, largura v) ja com +1 mm de folga
ESP32 = (57.0, 29.5)
PERF = (71.0, 51.0)      # placa ilhada 5 x 7 cm + folga
PCA   = (63.5, 26.5)      # 62,5 x 25,4 (Adafruit; medido 62,5 x 25,5) +1
BUCK  = (55.0, 25.0)      # XL4015: 54 x 23 (loja) / 53 x 24 (medido) -> cabe os dois
POCKET_PAD_H, LIP_H, LIP_T, LIP_LEN = 3.0, 4.0, 1.6, 9.0

# chave (furo = corpo da chave + folga). KCD1 comum: corpo 19 x 13, moldura 21 x 15
SW_W, SW_H, SW_V, SW_WC = 19.2, 13.0, -28.0, 25.0      # KCD1 padrao: corpo 19 x 12 + travas, moldura 21 x 15
SW_PANEL = 1.5            # [MEDIR] espessura de painel que a trava da chave aceita (ficha da chave)
SW_RECESS = 3.0           # margem do rebaixo em volta do furo

# P4 femea com borne (adaptador): cano redondo + corpo quadrado com borne
P4_TYPE = "painel"        # "painel" (jack com rosca e porca) ou "borne" (adaptador femea com borne + berco)
P4_PANEL_D = 11.0         # rosca medida ~10 mm (DC-022 vai de 10 a 10,8): furo 11, a aba de 14 mm cobre
P4_BARREL_D = 11.5        # furo para o cano do adaptador com borne
P4_BODY = 14.6            # largura/altura do corpo quadrado + folga
P4_WC = 25.0              # altura do centro
P4_CRADLE_U = (42.0, 56.0)
P4_STOP_U = 37.0          # [MEDIR] onde termina o corpo preto da P4 (lado de dentro); batente fica atras

# hastes da tampa (presas na parede, base em cone 45 graus)
POST_D, PILOT_D, PILOT_DEPTH = 9.0, 2.6, 14.0
POST_MERGE = 2.5          # quanto a haste entra na parede
INSERT_D, INSERT_DEPTH = 4.0, 6.5    # [MEDIR] furo do inserto M3 de latao (ex.: 4,0-4,2 x 5,7)
SCREW_RELIEF_D, SCREW_RELIEF = 3.2, 10.0
POST_FULL = 16.0          # comprimento cilindrico abaixo do topo
_ci = R_OUT - WALL        # raio interno do canto
_k = (R_OUT - WALL + POST_MERGE - POST_D/2) / math.sqrt(2)   # centro da haste em relacao ao centro do arco do canto
def _corner(su, sv):
    cu = (U0 + WALL + _ci) if su < 0 else (U1 - WALL - _ci)
    cv = (V0 + WALL + _ci) if sv < 0 else (V1 - WALL - _ci)
    return (cu + su*_k, cv + sv*_k, (-su/math.sqrt(2), -sv/math.sqrt(2)))
POSTS = [_corner(-1, -1), _corner(-1, 1), _corner(1, -1), _corner(1, 1),
         (3.0, V0 + WALL + POST_D/2 - POST_MERGE, (0.0, 1.0)), (3.0, V1 - WALL - POST_D/2 + POST_MERGE, (0.0, -1.0))]

# logos embutidos
INLAY_D = 1.2             # profundidade do rebaixo na parede
INLAY_PROUD = 1.5         # quanto a peca fica para fora (= alto relevo antigo)
INLAY_GAP = 0.15          # folga por lado
PLATE_T = 1.2             # placa da versao "placa" (fica rente a parede)
PLATE_MARGIN = 2.5        # borda da placa em volta do logo
LOGOS = {  # nome: (largura mm, centro (u,v,w), eixo x do logo, eixo y, normal para fora)
    "ufmt": (30.0, (U0, 0.0, 27.0), (0, -1, 0), (0, 0, 1), (-1, 0, 0)),
    "seta": (110.0, ((U0+U1)/2, V0, 31.0), (1, 0, 0), (0, 0, 1), (0, -1, 0)),
}

# ---------------- helpers ----------------
def box(u0,u1,v0,v1,w0,w1):
    return cq.Workplane("XY").box(u1-u0, v1-v0, w1-w0, centered=False).translate((u0, v0, w0))

def cyl(u,v,w0,w1,d):
    return cq.Workplane("XY").circle(d/2).extrude(w1-w0).translate((u,v,w0))

def rrect(u0,u1,v0,v1,r,h,w0=0.0):
    return (cq.Workplane("XY").rect(u1-u0, v1-v0).extrude(h)
            .edges("|Z").fillet(r).translate(((u0+u1)/2,(v0+v1)/2,w0)))

def pocket(u0,u1,v0,v1,lip_u0=True,pad=7.0):
    parts = []
    for cu,su in ((u0,1),(u1,-1)):
        for cv,sv in ((v0,1),(v1,-1)):
            pad_u = sorted((cu, cu+su*pad)); pad_v = sorted((cv, cv+sv*pad))
            parts.append(box(pad_u[0],pad_u[1],pad_v[0],pad_v[1],FLOOR-0.2,FLOOR+POCKET_PAD_H))
            lu = sorted((cu-su*LIP_T, cu)); lv = sorted((cv-sv*LIP_T, cv+sv*LIP_LEN))
            if lip_u0 or su < 0:     # sem batente na ponta u0 (pinos em angulo do PCA passam por ali)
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
    """Haste presa na parede: cilindro ate POST_FULL abaixo do topo e, abaixo disso, um cone
    obliquo que termina na parede. A geratriz mais inclinada fica a <= 45 graus da vertical,
    entao imprime sem suporte."""
    R = POST_D/2
    w_b = TUB_H - POST_FULL
    body = cyl(pu, pv, w_b - 0.01, TUB_H, POST_D)
    t_apex = -(R - POST_MERGE)                  # face da parede (haste entra POST_MERGE na parede)
    h = (R - t_apex) + 0.5                      # altura do cone: inclinacao maxima < 45 graus
    ax, ay = pu + n[0]*t_apex, pv + n[1]*t_apex
    c1 = cq.Wire.makeCircle(R, cq.Vector(pu, pv, w_b), cq.Vector(0, 0, 1))
    c2 = cq.Wire.makeCircle(0.6, cq.Vector(ax, ay, w_b - h), cq.Vector(0, 0, 1))
    cone = cq.Solid.makeLoft([c2, c1], True)
    return body.union(cq.Workplane("XY").newObject([cone]))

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
ESP_U = (3.0, 3.0+PERF[0]);  ESP_V = (9.5, 9.5+PERF[1])     # bolso da placa ilhada 5x7 (canto livre do arredondado da parede)
ESP_VC = 28.65                                                     # centro do ESP (colunas B e L da placa 5x7) = centro do USB-C
USB_W = 21.8                                                       # [MEDIR] centro do USB-C: calco 6 + placa 1,6 + barra femea 8,5 + espacador 2,5 + PCB 1,6 + 1,6
USB_HOLE = (14.0, 11.0)                                            # largura x altura (oval na vertical: absorve +-2 mm de erro de altura)
# furos de fixacao das placas (centro da placa +- metade do espacamento)
PCA_HOLES = (55.9, 19.0)   # [MEDIR] furos do PCA9685 (Adafruit: ~3,3 mm das bordas)
PERF_HOLES = (65.0, 45.0)  # [MEDIR] furos de canto da placa ilhada 5x7 (u, v)
# XL4015: 2 furos em diagonal (estimados pela foto): perto da saida no lado OUT-, perto da entrada no lado IN+
BUCK_HOLE_OUT = (8.0, 2.5)   # furo M3 a ~8 mm da ponta da SAIDA, no lado OUT-/IN- (medido, aproximado)
BUCK_HOLE_IN = (8.0, 2.5)    # furo M3 a ~8 mm da ponta da ENTRADA, no lado OUT+/IN+
STANDOFF_D = 5.6
BOARD_PILOT_D = 1.7        # parafuso M2 autoatarraxante (PCA e placa ilhada)
BUCK_PILOT_D = 2.5         # parafuso M3 autoatarraxante (o XL4015 vem com 2 parafusos M3)

def board_holes():
    """(u, v) de todos os furos de fixacao das placas"""
    out = []
    for (bu0,bu1),(bv0,bv1),(hs_u,hs_v) in ((PCA_U,PCA_V,PCA_HOLES),(ESP_U,ESP_V,PERF_HOLES)):
        cu, cv = (bu0+bu1)/2, (bv0+bv1)/2
        sd = 4.5 if hs_u == PERF_HOLES[0] else STANDOFF_D
        out += [(cu+su*hs_u/2, cv+sv_*hs_v/2, BOARD_PILOT_D, sd) for su in (-1,1) for sv_ in (-1,1)]
    # XL4015 (placa 0,5 mm para dentro do bolso). Entrada no lado +u, lado +/IN+ no lado -v
    xu0, xu1, xv0, xv1 = BUCK_U[0]+0.5, BUCK_U[1]-0.5, BUCK_V[0]+0.5, BUCK_V[1]-0.5
    out += [(xu0 + BUCK_HOLE_OUT[0], xv1 - BUCK_HOLE_OUT[1], BUCK_PILOT_D, STANDOFF_D), (xu1 - BUCK_HOLE_IN[0], xv0 + BUCK_HOLE_IN[1], BUCK_PILOT_D, STANDOFF_D)]
    return out        # para parafuso M2,5 autoatarraxante (ou M2)
PCA_U = (-66.0, -66.0+PCA[0]);        PCA_V = (12.5, 12.5+PCA[1])            # lado +v; pinos em angulo apontam para a frente (-u)
BUCK_U = (-69.0, -69.0+BUCK[0]);     BUCK_V = (-12.5-BUCK[1], -12.5)        # agora no lado -v (logo SETA)

# trilho: canaletas de encaixe. Os fios entram por cima, passando pelas abas (abertura menor que o
# fio), e ficam presos. Pensado para 2 fios de ~2 mm (18-20 AWG) lado a lado deitados no fundo.
RAIL_WIRE_D = 2.3                                          # [MEDIR] diametro EXTERNO do fio de potencia (18 AWG silicone ~2,3)
RAIL_IN = 2*RAIL_WIRE_D + 0.4                              # dois fios lado a lado
RAIL_T, RAIL_L = 1.6, 8.0
RAIL_LIP = (RAIL_IN - 0.75*RAIL_WIRE_D) / 2                # abertura = 75% do fio: entra por pressao
RAIL_LIP_W = FLOOR + RAIL_WIRE_D + 0.3                     # face de baixo da aba
RAIL_TOP = RAIL_LIP_W + 2.2
TRILHO = (
    [(u, -28.0, 'u') for u in (36.0, 22.0)] +                         # chave/P4 -> entrada do regulador (fusivel entre u=-10 e 14)
    [(-77.0, v, 'v') for v in (-15.0, 2.0, 19.0, 36.0)] +                  # saida do regulador ao longo da parede da frente
    [(u, 46.1, 'u') for u in (-66.0, -52.0)]                                 # ao longo da parede +v ate o borne do PCA
)

def rail(u, v, d):
    half = RAIL_IN/2
    prof_r = [(half, FLOOR-0.2), (half + RAIL_T, FLOOR-0.2), (half + RAIL_T, RAIL_TOP), (half, RAIL_TOP),
              (half - RAIL_LIP, RAIL_LIP_W + 0.5), (half - RAIL_LIP, RAIL_LIP_W), (half, RAIL_LIP_W)]
    prof_l = [(-x, y) for (x, y) in prof_r]
    out = None
    for prof in (prof_r, prof_l):
        if d == 'u':   # fios ao longo de u: perfil no plano (v, w)
            sk = cq.Workplane("YZ").polyline([(v + x, y) for x, y in prof]).close().extrude(RAIL_L).translate((u - RAIL_L/2, 0, 0))
        else:          # fios ao longo de v: perfil no plano (u, w)
            sk = cq.Workplane("XZ").polyline([(u + x, y) for x, y in prof]).close().extrude(RAIL_L/2, both=True).translate((0, v, 0))
        out = sk if out is None else out.union(sk)
    return out

# ---------------- caixa ----------------
def build_tub(ufmt_mode):
    tub = rrect(U0,U1,V0,V1,R_OUT,TUB_H)
    tub = tub.cut(rrect(U0+WALL,U1-WALL,V0+WALL,V1-WALL,R_OUT-WALL,TUB_H,w0=FLOOR))
    for cu in ((U0+U1)/2 - 55.0, (U0+U1)/2 + 55.0):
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
    # placa ilhada: calcos de canto pequenos (3,5 mm) para nao ficarem embaixo das ilhas soldadas
    for (u0,u1),(v0,v1),l0,pd_ in ((ESP_U,ESP_V,True,3.5),(PCA_U,PCA_V,False,7.0),(BUCK_U,BUCK_V,True,7.0)):
        tub = tub.union(pocket(u0,u1,v0,v1,l0,pd_))
    # furos-guia dos parafusos das placas (nos calcos)
    for (hu, hv, pd, sd) in board_holes():
        tub = tub.union(cyl(hu, hv, FLOOR-0.2, FLOOR+POCKET_PAD_H, sd))               # coluna (onde nao ha calco)
        tub = tub.cut(cyl(hu, hv, 1.0, FLOOR+POCKET_PAD_H+0.1, pd))
    for (u,v,d) in TRILHO:
        tub = tub.union(rail(u,v,d))
    # berco da P4 (so para o adaptador com borne)
    pu0, pu1 = P4_CRADLE_U; half = P4_BODY/2; wb = P4_WC - half
    if P4_TYPE == "borne":
      tub = _p4_cradle(tub, pu0, pu1, half, wb)
    return _tub_rest(tub, ufmt_mode)

def _p4_cradle(tub, pu0, pu1, half, wb):
    cradle = box(pu0, pu1, -half-2.4, half+2.4, FLOOR-0.2, P4_WC + 2.0)
    cradle = cradle.cut(box(pu0-1, pu1+1, -half, half, wb, P4_WC + 3.0))
    cradle = cradle.cut(box((pu0+pu1)/2-2.0, (pu0+pu1)/2+2.0, -half-3, half+3, wb-3.5, wb-1.5))   # abracadeira
    tub = tub.union(cradle)
    # batente atras do corpo da P4 (dois pilares: o meio fica livre para o cabo do servo da base)
    for sgn in (-1, 1):
        tub = tub.union(box(P4_STOP_U-2.0, P4_STOP_U, sgn*3.2 if sgn > 0 else -half, half if sgn > 0 else -3.2,
                            FLOOR-0.2, wb+3.0))
    return tub

def _tub_rest(tub, ufmt_mode):
    # hastes da tampa (presas na parede)
    for (pu,pv,n) in POSTS:
        tub = tub.union(wall_post(pu,pv,n))
        tub = tub.cut(cyl(pu,pv,TUB_H-INSERT_DEPTH,TUB_H+0.1,INSERT_D))          # inserto M3 a quente
        tub = tub.cut(cyl(pu,pv,TUB_H-SCREW_RELIEF,TUB_H-INSERT_DEPTH+0.1,SCREW_RELIEF_D))
    # parede traseira: USB-C com rasgos, P4, chave
    esp_vc = ESP_VC
    usb_w = USB_W
    def stadium_x(vc, wc, lv, hw):
        sk = cq.Workplane("YZ").center(vc, wc).slot2D(max(lv, hw), min(lv, hw), 0 if lv >= hw else 90)
        return sk.extrude(WALL+2).translate((U1-WALL-1, 0, 0))
    tub = tub.cut(cq.Workplane("YZ").center(esp_vc, usb_w).rect(*USB_HOLE).extrude(WALL+2)
                  .edges("|X").fillet(2.0).translate((U1-WALL-1, 0, 0)))
    for k in range(2):
        for sgn in (-1, 1):
            tub = tub.cut(stadium_x(esp_vc + sgn*(10.5 + 4.0*k), usb_w, 2.2, 9.0))
    p4d = P4_PANEL_D if P4_TYPE == "painel" else P4_BARREL_D
    tub = tub.cut(cq.Workplane("YZ").circle(p4d/2).extrude(WALL+2).translate((U1-WALL-1,0,P4_WC)))
    tub = tub.cut(box(U1-WALL-1,U1+1, SW_V-SW_W/2, SW_V+SW_W/2, SW_WC-SW_H/2, SW_WC+SW_H/2))
    # rebaixo por dentro: parede fica com SW_PANEL em volta da chave (a trava de pressao engata)
    tub = tub.cut(box(U1-WALL-1, U1-SW_PANEL, SW_V-SW_W/2-SW_RECESS, SW_V+SW_W/2+SW_RECESS,
                      SW_WC-SW_H/2-SW_RECESS, SW_WC+SW_H/2+SW_RECESS))
    for k in range(6):
        uc = -62.0 + k*10.0
        tub = tub.cut(box(uc-1.5,uc+1.5, V1-WALL-1, V1+1, 14.0, 30.0))
    # rebaixos dos logos
    tub = tub.cut(inlay_cutter("seta", "letras"))
    tub = tub.cut(inlay_cutter("ufmt", ufmt_mode))
    return tub

LIP_H, LIP_W, LIP_GAP = 2.0, 1.6, 0.3          # labio da tampa (entra na caixa)
RING_R, RING_W, RING_H = 40.0, 2.0, 3.0         # nervura circular sob a tampa
PTFE_R, PTFE_D = (41.0, 47.0), 1.0              # [MEDIR] rebaixo para anel de PTFE/feltro sob a mesa giratoria (r interno, r externo), profundidade
SLOT_C = (-58.0, 26.0); SLOT_L, SLOT_W, SLOT_CH = 24.0, 10.0, 1.0
VENT_N, VENT_U0, VENT_P, VENT_VC, VENT_L, VENT_W = 5, -66.0, 4.0, -26.0, 16.0, 2.0

def build_lid():
    lid = rrect(U0,U1,V0,V1,R_OUT,LID_T)
    # labio de encaixe (anel por baixo, rente a parede interna)
    lip = rrect(U0+WALL+LIP_GAP, U1-WALL-LIP_GAP, V0+WALL+LIP_GAP, V1-WALL-LIP_GAP, R_OUT-WALL-LIP_GAP, LIP_H+0.1, w0=-LIP_H)
    lip = lip.cut(rrect(U0+WALL+LIP_GAP+LIP_W, U1-WALL-LIP_GAP-LIP_W, V0+WALL+LIP_GAP+LIP_W, V1-WALL-LIP_GAP-LIP_W,
                        R_OUT-WALL-LIP_GAP-LIP_W, LIP_H+0.3, w0=-LIP_H-0.1))
    for (pu,pv,_n) in POSTS:
        lip = lip.cut(cyl(pu,pv,-LIP_H-1,1,POST_D+1.2))
    lid = lid.union(lip)
    # nervura circular (enrijece a tampa em volta da mesa giratoria)
    ring = cyl(0,0,-RING_H,0.1,2*RING_R+RING_W).cut(cyl(0,0,-RING_H-1,1,2*RING_R-RING_W))
    lid = lid.union(ring)
    # ancoras de abracadeira dos cabos dos servos (dos dois lados do rasgo)
    for dv in (-11.0, 11.0):
        a_ = box(SLOT_C[0]-5, SLOT_C[0]+5, SLOT_C[1]+dv-3, SLOT_C[1]+dv+3, -6.0, 0.1)
        a_ = a_.cut(box(SLOT_C[0]-6, SLOT_C[0]+6, SLOT_C[1]+dv-3.5, SLOT_C[1]+dv+3.5, -4.5, -2.5))   # passagem da abracadeira
        lid = lid.union(a_)
    lid = lid.cut(cyl(0,0,-RING_H-1,LID_T+1,24.0))
    # rebaixo do anel de PTFE no topo
    lid = lid.cut(cyl(0,0,LID_T-PTFE_D,LID_T+1,2*PTFE_R[1]).cut(cyl(0,0,LID_T-PTFE_D-1,LID_T+2,2*PTFE_R[0])))
    # rasgo do chicote (lado +v, fora do raio da mesa giratoria) com chanfro em cima e embaixo
    slot = cq.Workplane("XY").slot2D(SLOT_L,SLOT_W,0).extrude(LID_T+2).translate((SLOT_C[0], SLOT_C[1], -1))
    lid = lid.cut(slot)
    for w0, w1, grow in ((LID_T-SLOT_CH, LID_T+0.01, 1), (-0.01, SLOT_CH, -1)):
        lo = cq.Workplane("XY").workplane(offset=w0).center(*SLOT_C).slot2D(SLOT_L + (0 if grow>0 else 2*SLOT_CH), SLOT_W + (0 if grow>0 else 2*SLOT_CH), 0)
        ch = lo.workplane(offset=w1-w0).slot2D(SLOT_L + (2*SLOT_CH if grow>0 else 0), SLOT_W + (2*SLOT_CH if grow>0 else 0), 0).loft()
        lid = lid.cut(ch)
    # ventilacao sobre o regulador (fora do raio da mesa giratoria, espelhando o rasgo dos cabos)
    for k in range(VENT_N):
        uc = VENT_U0 + k*VENT_P
        lid = lid.cut(cq.Workplane("XY").center(uc, VENT_VC).slot2D(VENT_L, VENT_W, 90).extrude(LID_T+LIP_H+4).translate((0,0,-LIP_H-2)))
    for (pu,pv,_n) in POSTS:
        lid = lid.cut(cyl(pu,pv,-LIP_H-1,LID_T+1,3.4))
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
        export(to_original(build_tub(mode).val(), 0.0), f"{out}/caixa_v13_ufmt_{mode}")
    export(to_original(build_lid().val(), TUB_H), f"{out}/tampa_v13")
    # pecas dos logos: na posicao da montagem (para o Fusion) e deitadas para imprimir
    for name, mode in ((("seta", "letras"), ("ufmt", "placa"), ("ufmt", "letras")) if "--logos" in sys.argv else ()):
        loc = inlay_piece_local(name, mode)
        export(to_original(on_wall(name, loc).val(), 0.0), f"{out}/logo_{name}_{mode}_montado")
        flat = loc.translate(cq.Vector(0, 0, INLAY_D))          # costas no z=0 (mesa da impressora)
        cq.exporters.export(cq.Workplane("XY").newObject([flat]), f"{out}/logo_{name}_{mode}_impressao.stl",
                            tolerance=0.02, angularTolerance=0.1)
