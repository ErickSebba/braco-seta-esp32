"""
Montagem da eletronica dentro da caixa v13 (placa ilhada 5x7, caixa 163 x 130, medidas reais) (modelos simplificados + fios).
Gera um STEP de montagem com cores, nas coordenadas da caixa (mesmo sistema do gerar_base_v8).

Ligacoes:
  P4 (+) -> chave -> fusivel -> XL4015 IN+    P4 (-) -> XL4015 IN-
  XL4015 OUT+/OUT- (6,0 V) -> borne V+/GND do PCA9685
  (fios pelo trilho: fundo do lado -v, parede da frente, parede +v) + capacitor 1000 uF no borne
  fusivel 5 A em linha no fio + (no vao do trilho do fundo)
  placa ilhada: V+ -> diodo Schottky (1N5819) -> VIN, capacitor 470 uF no VIN, pull-up 10k OE -> 3V3
  PCA9685 barra lateral (GND, OE, SCL, SDA, VCC, V+) -> 6 jumpers dupont -> barra da placa ilhada
  placa ilhada: SCL->D22, SDA->D21, OE->D4, GND->GND, VCC->3V3, V+->VIN do ESP32
  servos: canal 0 = base (cabo pelo tunel da nervura), canais 1-5 sobem pelo rasgo da tampa
"""
import sys, os, math
import cadquery as cq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gerar_base_v13 as G

PAD = G.FLOOR + G.POCKET_PAD_H          # 6.0: topo dos calcos
PCB = 1.6
TOP = PAD + PCB                         # 7.6: face de cima das placas

def C(r, g, b): return cq.Color(r/255, g/255, b/255)
COL = dict(pcb_green=C(20, 110, 60), pcb_blue=C(25, 70, 160), pcb_purple=C(60, 40, 90), perf=C(205, 160, 95),
           black=C(25, 25, 25), metal=C(190, 190, 195), gold=C(212, 175, 55), tblue=C(30, 90, 200),
           tgreen=C(40, 200, 60), servo=C(40, 50, 75), red=C(220, 30, 30), wblack=C(35, 35, 35),
           yellow=C(240, 200, 20), blue=C(30, 110, 230), orange=C(250, 130, 20), white=C(235, 235, 235),
           brown=C(110, 70, 40), capblue=C(30, 50, 140), heat=C(150, 150, 160))

assy = cq.Assembly(name="Eletronica")
def add(shape, name, color):
    if isinstance(shape, cq.Workplane): shape = shape.val()
    assy.add(G.to_original(shape, 0.0).val(), name=name, color=COL[color])

def B(u0, u1, v0, v1, w0, w1): return G.box(u0, u1, v0, v1, w0, w1).val()
def Cy(u, v, w0, w1, d): return G.cyl(u, v, w0, w1, d).val()
def comp(*shapes):
    out = []
    for s in shapes: out += s.Solids() if hasattr(s, "Solids") else [s]
    return cq.Compound.makeCompound(out)

def wire(pts, d):
    """fio: cilindros entre os pontos + esferas nas dobras"""
    r = d/2; sols = []
    P = [cq.Vector(*p) for p in pts]
    for a, b in zip(P[:-1], P[1:]):
        L = (b - a).Length
        if L < 1e-6: continue
        sols.append(cq.Solid.makeCylinder(r, L, a, (b - a).normalized()))
    for p in P[1:-1]: sols.append(cq.Solid.makeSphere(r, p, angleDegrees1=-90, angleDegrees2=90))
    return cq.Compound.makeCompound(sols)

# ======================= PLACAS / COMPONENTES =======================
# --- XL4015 51 x 21 (bolso do lado -v). Entrada no lado +u; lado "+" (IN+/OUT+) no lado -v
xu0, xu1, xv0, xv1 = G.BUCK_U[0]+0.5, G.BUCK_U[1]-0.5, G.BUCK_V[0]+1.0, G.BUCK_V[1]-1.0
xvc = (xv0+xv1)/2
add(B(xu0, xu1, xv0, xv1, PAD, TOP), "XL4015 placa (54 x 23)", "pcb_blue")
add(Cy(xu0+6.5, xvc-1.5, TOP, TOP+10, 8), "XL4015 capacitor saida 220uF", "metal")
add(Cy(xu0+17.5, xvc-3.0, TOP, TOP+7, 12), "XL4015 indutor (toroide)", "orange")
fins = [B(xu0+25+2*k, xu0+25.8+2*k, xvc+0.5, xvc+8.5, TOP, TOP+6) for k in range(5)]
add(comp(B(xu0+25, xu0+34, xvc+0.5, xvc+8.5, TOP, TOP+1.5), *fins), "XL4015 dissipador", "heat")
add(B(xu0+23, xu0+28, xv0+0.5, xv0+5.5, TOP, TOP+10), "XL4015 trimpot (ajustar 6,0 V)", "tblue")
add(Cy(xu1-6.5, xvc-0.5, TOP, TOP+10, 8), "XL4015 capacitor entrada 220uF", "metal")
XIN_P, XIN_N = (xu1-1.7, xv0+1.5), (xu1-1.7, xv1-1.5)
XOUT_P, XOUT_N = (xu0+1.7, xv0+1.5), (xu0+1.7, xv1-1.5)
add(comp(*[Cy(u, v, TOP, TOP+0.6, 2.6) for (u, v) in (XIN_P, XIN_N, XOUT_P, XOUT_N)]), "XL4015 ilhas IN/OUT", "metal")

# --- PCA9685 59 x 22 (bolso do lado +v). Barra dos servos no lado -v, borne no lado +v (parede),
#     barra em angulo (populada) virada para a frente (-u), ilhas sem barra na ponta +u (fios soldados)
pu0, pu1, pv0, pv1 = G.PCA_U[0]+0.5, G.PCA_U[1]-0.5, G.PCA_V[0]+0.5, G.PCA_V[1]-0.5
pvc = (pv0+pv1)/2
add(B(pu0, pu1, pv0, pv1, PAD, TOP), "PCA9685 placa (62,5 x 25,4)", "pcb_blue")
add(B(-40, -32, pvc-3, pvc+3, TOP, TOP+1.5), "PCA9685 chip", "black")
CH_U = [pu0 + 6.5 + 1.27 + 2.54*i + 1.0*(i//4) for i in range(16)]
SROW = [pv0 + 1.5 + 2.54*k for k in range(3)]   # GND, V+, PWM
add(comp(*[B(CH_U[4*g]-1.27, CH_U[4*g+3]+1.27, pv0+0.2, pv0+7.8, TOP, TOP+2.5) for g in range(4)]), "PCA9685 barras dos servos (16 canais)", "black")
add(comp(*[B(u-0.32, u+0.32, v-0.32, v+0.32, TOP+2.5, TOP+8.5) for u in CH_U for v in SROW]), "PCA9685 pinos servos", "gold")
add(comp(*[B(u-1.27, u+1.27, pv0+0.2, pv0+7.8, TOP+2.5, TOP+16.5) for u in CH_U[:6]]), "Conectores dos servos (canais 0-5)", "black")
TB_U = (pu0 + pu1)/2
add(B(TB_U-5, TB_U+5, pv1-7.5, pv1+0.5, TOP, TOP+10), "PCA9685 borne (V+ lado -u, GND lado +u - confira)", "tgreen")
add(Cy(pu0+10, pv1-5, TOP, TOP+10, 8), "PCA9685 capacitor da placa (confira o valor)", "black")
add(Cy(-24, pvc+5, TOP, TOP+18, 10), "Capacitor 1000uF 16V (no borne)", "capblue")
EH_V = [pvc - 6.35 + 2.54*i for i in range(6)]
add(B(pu0-6.0, pu0+2.5, EH_V[0]-1.27, EH_V[-1]+1.27, TOP, TOP+2.5), "PCA9685 barra em angulo (frente)", "black")
add(comp(*[B(pu0-6.0, pu0, v-0.32, v+0.32, TOP+0.9, TOP+1.6) for v in EH_V]), "PCA9685 pinos em angulo", "gold")
HDR_U = pu1 - 1.5
HDR_V = EH_V
add(comp(*[Cy(HDR_U, v, TOP, TOP+0.3, 1.8) for v in HDR_V]), "PCA9685 ilhas V+ VCC SDA SCL OE GND (fios soldados)", "gold")

# --- placa ilhada 5x7 (18 colunas A-R ao longo de v, 24 linhas ao longo de u) + ESP32 DevKit 30 pinos
bu0, bu1, bv0, bv1 = G.ESP_U[0]+0.5, G.ESP_U[1]-0.5, G.ESP_V[0]+0.5, G.ESP_V[1]-0.5
add(B(bu0, bu1, bv0, bv1, PAD, TOP), "Placa ilhada 5x7 cm", "perf")
NC, NR = 18, 24
mv = ((bv1-bv0) - (NC-1)*2.54)/2; mu = ((bu1-bu0) - (NR-1)*2.54)/2
COLS = "ABCDEFGHIJKLMNOPQR"
def H(c, r):  # furo: coluna 'A'.., linha 1.. (linha 1 = frente)
    return (bu0 + mu + 2.54*(r-1), bv0 + mv + 2.54*COLS.index(c))
add(comp(*[Cy(*H(c, r), TOP-0.01, TOP+0.05, 1.6) for c in COLS for r in range(1, NR+1)]), "Placa ilhada ilhas", "gold")
for (hu, hv, _pd, _sd) in G.board_holes():
    add(Cy(hu, hv, TOP, TOP+1.6, 3.8 if _pd < 2 else 5.4), f"Parafuso ({hu:.0f},{hv:.0f})", "metal")
ROW_A, ROW_B = H('B', 1)[1], H('L', 1)[1]           # colunas das barras femea (B: lado VIN, L: lado 3V3)
PIN_U = [H('B', 24 - k)[0] for k in range(15)]      # k=0 -> linha 24 (ponta do USB)
FEM_TOP = TOP + 8.5
add(comp(B(PIN_U[-1]-1.27, PIN_U[0]+1.27, ROW_A-1.27, ROW_A+1.27, TOP, FEM_TOP),
         B(PIN_U[-1]-1.27, PIN_U[0]+1.27, ROW_B-1.27, ROW_B+1.27, TOP, FEM_TOP)), "Barras femea 15p B10-B24 e L10-L24", "black")
EB = FEM_TOP + 2.5
add(comp(B(PIN_U[-1]-1.27, PIN_U[0]+1.27, ROW_A-1.27, ROW_A+1.27, FEM_TOP, EB),
         B(PIN_U[-1]-1.27, PIN_U[0]+1.27, ROW_B-1.27, ROW_B+1.27, FEM_TOP, EB)), "ESP32 barras macho", "black")
EU1 = PIN_U[0] + 4.0; EU0 = EU1 - 51.5
add(B(EU0, EU1, G.ESP_VC-14.15, G.ESP_VC+14.15, EB, EB+PCB), "ESP32 DevKit PCB", "black")
add(B(EU0+6, EU0+24, G.ESP_VC-9, G.ESP_VC+9, EB+PCB, EB+PCB+3.2), "ESP32 modulo (blindagem)", "metal")
add(B(EU1-6.0, EU1+1.4, G.ESP_VC-4.45, G.ESP_VC+4.45, EB+PCB, EB+PCB+3.2), "ESP32 USB-C", "metal")
add(comp(B(EU1-7.5, EU1-4.5, G.ESP_VC-12, G.ESP_VC-8, EB+PCB, EB+PCB+1.5), B(EU1-7.5, EU1-4.5, G.ESP_VC+8, G.ESP_VC+12, EB+PCB, EB+PCB+1.5)),
    "ESP32 botoes EN BOOT", "metal")
# protecao do VIN e pull-up do OE (frente da placa, fora da sombra do ESP)
u, v = H('A', 1); u2, _ = H('A', 5)
add(cq.Solid.makeCylinder(1.35, 5.2, cq.Vector((u+u2)/2-2.6, v, TOP+1.4), cq.Vector(1, 0, 0)), "Diodo 1N5819: anodo A1, catodo A5", "black")
cu_, cv_ = H('C', 4); cv2 = H('D', 4)[1]
add(Cy(cu_, (cv_+cv2)/2, TOP, TOP+11, 6.3), "Capacitor 470uF 10V: + C4, - D4", "capblue")
ru, rv = H('H', 3); rv2 = H('I', 3)[1]
add(B(ru-1.0, ru+1.0, rv+0.3, rv2-0.3, TOP, TOP+6.5), "Resistor 10k em pe: H3-I3 (OE -> 3V3)", "capblue")
PH_U = H('A', 1)[0]
PERF_LAND = {"V+": 'B', "GND": 'D', "VCC": 'H', "OE": 'I', "SDA": 'J', "SCL": 'K'}
PCA_ORDER = ["V+", "VCC", "SDA", "SCL", "OE", "GND"]   # ilhas da ponta do PCA (v crescente), como na serigrafia
print("centro do USB-C (w) =", EB + PCB + 1.6, " furo da caixa =", G.USB_W)


DU = G.U1 - 70.0
# --- jack P4 de painel com rosca (2,1 x 5,5), preso na parede de tras com porca
p4w = G.P4_WC
add(cq.Solid.makeCylinder(7.0, 1.5, cq.Vector(G.U1, 0, p4w), cq.Vector(1, 0, 0)), "Jack P4 aba frontal", "black")
add(cq.Solid.makeCylinder(2.75, 0.4, cq.Vector(G.U1+1.5, 0, p4w), cq.Vector(1, 0, 0)), "Jack P4 boca", "metal")
add(cq.Solid.makeCylinder(5.0, 13.0, cq.Vector(G.U1-13.0, 0, p4w), cq.Vector(1, 0, 0)), "Jack P4 rosca", "black")
nut = cq.Workplane("YZ").polygon(6, 15.0).extrude(2.5).translate((G.U1-G.WALL-2.5, 0, p4w)).val()
add(nut, "Jack P4 porca", "metal")
add(cq.Solid.makeCylinder(4.5, 3.0, cq.Vector(G.U1-16.0, 0, p4w), cq.Vector(1, 0, 0)), "Jack P4 isolante", "orange")
add(comp(B(G.U1-20.0, G.U1-16.0, -3.4, -2.6, p4w-2, p4w+2), B(G.U1-20.0, G.U1-16.0, 2.6, 3.4, p4w-2, p4w+2)),
    "Jack P4 terminais (+ pino central / - carcaca; o 3o e a chave interna)", "metal")

# --- chave KCD1-102 (3 terminais: 1b, 1 comum, 1a)
sv, sw = G.SW_V, G.SW_WC
add(B(52.0+DU, 67.0+DU, sv-9.5, sv+9.5, sw-6.0, sw+6.0), "Chave KCD1 corpo (19 x 12)", "black")
add(B(70.0+DU, 72.5+DU, sv-10.5, sv+10.5, sw-7.5, sw+7.5), "Chave KCD1 moldura (21 x 15)", "black")
add(comp(*[B(46.5+DU, 52.0+DU, sv+dv-0.4, sv+dv+0.4, sw-2.4, sw+2.4) for dv in (-5.0, 0.0, 5.0)]), "Chave terminais 1b / 1 / 1a", "metal")
SW_COM, SW_OUT = (47.0+DU, sv, sw), (47.0+DU, sv-5.0, sw)    # comum <- P4 (+) ; 1b -> fusivel

# --- servo da base (referencia de espaco)
add(comp(B(-30.6, 10.1, -9.9, 9.9, 9.5, 47.0), B(-37.5, 16.9, -9.9, 9.9, 38.0, 40.5)), "Servo MG996R da base (referencia)", "servo")

# ======================= FIOS =======================
F = G.RAIL_WIRE_D; S = 1.6; T = 0.9; SERVO = 2.2
WF = G.FLOOR + F/2      # fio deitado no fundo, dentro das canaletas
OFF = F/2 + 0.1
VA, VB = -28.0 - OFF, -28.0 + OFF   # pistas no fundo (+ por fora, - por dentro)
UA, UB = -77.0 - OFF, -77.0 + OFF   # pistas na parede da frente
WA, WB = 46.1 + OFF, 46.1 - OFF     # pistas na parede +v
FUSE_V, FUSE_W, FUSE_U = -32.6, G.FLOOR + 4.0, (-10.0, 14.0)
add(cq.Solid.makeCylinder(4.0, FUSE_U[1]-FUSE_U[0], cq.Vector(FUSE_U[0], FUSE_V, FUSE_W), cq.Vector(1, 0, 0)), "Porta-fusivel em linha (entrada, 4 A)", "black")
TP, TN = TB_U - 2.5, TB_U + 2.5   # parafusos do borne do PCA (V+, GND)
P4_P, P4_N = (G.U1-20.0, -3.0, p4w), (G.U1-20.0, 3.0, p4w)
add(wire([P4_P, (48+DU, -6, 29), (46+DU, sv, 29), SW_COM], F), "Fio P4+ -> chave (comum)", "red")
add(wire([SW_OUT, (44+DU, sv-5.0, 24), (43+DU, VA, 9), (41+DU, VA, WF), (16, VA, WF), (FUSE_U[1], FUSE_V, FUSE_W)], F), "Fio chave -> fusivel", "red")
add(wire([(FUSE_U[0], FUSE_V, FUSE_W), (-14, XIN_P[1], 12), (XIN_P[0], XIN_P[1], 12), (XIN_P[0], XIN_P[1], TOP+0.6)], F),
    "Fio fusivel -> XL4015 IN+", "red")
add(wire([P4_N, (48+DU, 4, 20), (45+DU, -12, 12), (41.5+DU, VB, 7.5), (41+DU, VB, WF),
          (-8, VB, WF), (-12, -20, 12), (XIN_N[0], XIN_N[1], 12), (XIN_N[0], XIN_N[1], TOP+0.6)], F), "Fio P4- -> XL4015 IN-", "wblack")
add(wire([(XOUT_P[0], XOUT_P[1], TOP+0.6), (XOUT_P[0], XOUT_P[1], 12), (-73, XOUT_P[1]+1.5, 12), (UA, -23, WF), (UA, WA, WF),
          (TP, WA, WF), (TP, 45.5, 9.5), (TP, pv1+3.5, 12), (TP, pv1+0.6, 12)], F), "Fio XL4015 OUT+ -> PCA V+ (6 V)", "red")
add(wire([(XOUT_N[0], XOUT_N[1], TOP+0.6), (XOUT_N[0], XOUT_N[1], 14), (-71, XOUT_N[1]-2.5, 14), (UB, -23, WF), (UB, WB, WF),
          (TN, WB, WF), (TN, pv1+3.5, 12), (TN, pv1+0.6, 12)], F), "Fio XL4015 OUT- -> PCA GND", "wblack")

SIGCOL = {"GND": "wblack", "OE": "white", "SCL": "yellow", "SDA": "blue", "VCC": "orange", "V+": "red"}
DTOP = TOP + 16.5
for i, nm in enumerate(PCA_ORDER):
    lu, lv = H(PERF_LAND[nm], 1)
    h = TOP + 7 + 1.7*i
    add(wire([(HDR_U, HDR_V[i], TOP+0.3), (HDR_U, HDR_V[i], h), (lu - 3.0, lv, h), (lu, lv, TOP+0.3)], S),
        f"Fio {nm} (PCA -> placa ilhada {PERF_LAND[nm]}1, soldado)", SIGCOL[nm])
# ligacoes por baixo da placa ilhada (fio estanhado) - ver desenho placa_ilhada_5x7.png
def trace(holes, nm, col):
    pts = [(*H(c, r), TOP - PCB - 0.5) for c, r in holes]
    add(wire(pts, T), f"Ligacao por baixo: {nm}", col)
trace([('A', 5), ('A', 24), ('B', 24)], "VIN A5-A24-B24", "red")
trace([('A', 5), ('B', 5), ('C', 5), ('C', 4)], "VIN -> + do capacitor (A5-B5-C5-C4)", "red")
trace([('B', 1), ('A', 1)], "V+ -> anodo do diodo", "red")
trace([('D', 1), ('D', 23), ('B', 23)], "GND D1-D23-C23-B23", "wblack")
trace([('H', 1), ('H', 24), ('L', 24)], "VCC H1-H24-L24 (3V3)", "orange")
trace([('I', 1), ('I', 20), ('L', 20)], "OE I1-I20-L20 (D4)", "white")
trace([('J', 1), ('J', 14), ('L', 14)], "SDA J1-J14-L14 (D21)", "blue")
trace([('K', 1), ('K', 11), ('L', 11)], "SCL K1-K11-L11 (D22)", "yellow")

# cabos dos servos (canais 0-5 na ponta da frente do PCA, perto do rasgo da tampa)
add(wire([(10.1, 0, 13), (36, 0, 13), (39.5, 0, 13), (39.5, 11.0, 13), (1, 11.0, 13), (0.5, 12.0, 40),
          (CH_U[0], 12.0, 40), (CH_U[0], SROW[1], 30), (CH_U[0], SROW[1], DTOP)], SERVO), "Cabo servo base -> canal 0", "brown")
for i in range(1, 6):
    ue = -58.0 + (i - 3)*3.2
    add(wire([(CH_U[i], SROW[1], DTOP), (CH_U[i], SROW[1], DTOP + 6), (ue, 26.0, 50), (ue, 26.0, 62)], SERVO),
        f"Cabo servo canal {i} (sobe pela tampa)", "brown")

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    assy.save(f"{out}/montagem_eletronica.step")
    print("ok", len(assy.children), "partes")
