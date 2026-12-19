"""
Montagem da eletronica dentro da caixa v12 (medidas reais do PCA e do XL4015, jack P4 de painel, chave KCD1-102) (modelos simplificados + fios).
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
import gerar_base_v12 as G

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
xu0, xu1, xv0, xv1 = G.BUCK_U[0]+0.5, G.BUCK_U[1]-0.5, G.BUCK_V[0]+0.5, G.BUCK_V[1]-0.5
xvc = (xv0+xv1)/2
add(B(xu0, xu1, xv0, xv1, PAD, TOP), "XL4015 placa (51 x 21)", "pcb_blue")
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
add(B(pu0, pu1, pv0, pv1, PAD, TOP), "PCA9685 placa (59 x 22)", "pcb_blue")
add(B(-40, -32, pvc-3, pvc+3, TOP, TOP+1.5), "PCA9685 chip", "black")
CH_U = [pu0 + 6.5 + 1.27 + 2.54*i + 1.0*(i//4) for i in range(16)]
SROW = [pv0 + 1.5 + 2.54*k for k in range(3)]   # GND, V+, PWM
add(comp(*[B(CH_U[4*g]-1.27, CH_U[4*g+3]+1.27, pv0+0.2, pv0+7.8, TOP, TOP+2.5) for g in range(4)]), "PCA9685 barras dos servos (16 canais)", "black")
add(comp(*[B(u-0.32, u+0.32, v-0.32, v+0.32, TOP+2.5, TOP+8.5) for u in CH_U for v in SROW]), "PCA9685 pinos servos", "gold")
add(comp(*[B(u-1.27, u+1.27, pv0+0.2, pv0+7.8, TOP+2.5, TOP+16.5) for u in CH_U[:6]]), "Conectores dos servos (canais 0-5)", "black")
TB_U = -36.0
add(B(TB_U-5, TB_U+5, pv1-7.5, pv1+0.5, TOP, TOP+10), "PCA9685 borne (V+ lado -u, GND lado +u - confira)", "tgreen")
add(Cy(pu0+10, pv1-5, TOP, TOP+10, 8), "PCA9685 capacitor da placa (confira o valor)", "black")
add(Cy(-24, pvc+5, TOP, TOP+18, 10), "Capacitor 1000uF 16V (no borne)", "capblue")
EH_V = [pvc - 6.35 + 2.54*i for i in range(6)]
add(B(pu0-6.0, pu0+2.5, EH_V[0]-1.27, EH_V[-1]+1.27, TOP, TOP+2.5), "PCA9685 barra em angulo (frente)", "black")
add(comp(*[B(pu0-6.0, pu0, v-0.32, v+0.32, TOP+0.9, TOP+1.6) for v in EH_V]), "PCA9685 pinos em angulo", "gold")
HDR_U = pu1 - 1.5
HDR_V = EH_V
add(comp(*[Cy(HDR_U, v, TOP, TOP+0.3, 1.8) for v in HDR_V]), "PCA9685 ilhas V+ VCC SDA SCL OE GND (fios soldados)", "gold")

# --- placa ilhada 4x6 + ESP32 DevKit 30 pinos (removivel em barras femea)
bu0, bu1, bv0, bv1 = 4.5, 64.5, 11.0, 51.0
add(B(bu0, bu1, bv0, bv1, PAD, TOP), "Placa ilhada 4x6 cm", "perf")
holes = [Cy(bu0+1.27+2.54*i, bv0+1.27+2.54*j, TOP-0.01, TOP+0.05, 1.6)
         for i in range(23) for j in range(15)]
add(comp(*holes), "Placa ilhada ilhas", "gold")
PH_U = 10.0
PERF_HDR_V = [20.0 + 2.54*i for i in range(6)]   # barra da placa ilhada (entre as fileiras do ESP)
PERF_ORDER = ["SCL", "SDA", "OE", "GND", "VCC", "V+"]   # ordem da barra da placa ilhada (v crescente)
PCA_ORDER = ["V+", "VCC", "SDA", "SCL", "OE", "GND"]   # ilhas da ponta do PCA (v crescente), como na serigrafia
# protecao do VIN e pull-up do OE (na placa ilhada)
add(Cy(9.5, 40.5, TOP, TOP+11, 6.3), "Capacitor 470uF 10V no VIN", "capblue")
add(cq.Solid.makeCylinder(1.35, 5.2, cq.Vector(18.0, 47.5, TOP+1.4), cq.Vector(1, 0, 0)), "Diodo Schottky 1N5819 (V+ -> VIN)", "black")
add(cq.Solid.makeCylinder(0.9, 6.0, cq.Vector(30.0, 47.5, TOP+1.0), cq.Vector(1, 0, 0)), "Resistor 10k pull-up OE -> 3V3", "capblue")
for (hu, hv) in G.board_holes():
    add(Cy(hu, hv, TOP, TOP+1.6, 3.8), f"Parafuso M2 ({hu:.0f},{hv:.0f})", "metal")
ROW_A, ROW_B = ESP_A, ESP_B = G.ESP_VC - 12.7, G.ESP_VC + 12.7
PIN_U = [61.5 - 2.54*k for k in range(15)]
FEM_TOP = TOP + 8.5
add(comp(B(PIN_U[-1]-1.27, PIN_U[0]+1.27, ROW_A-1.27, ROW_A+1.27, TOP, FEM_TOP),
         B(PIN_U[-1]-1.27, PIN_U[0]+1.27, ROW_B-1.27, ROW_B+1.27, TOP, FEM_TOP)), "Barras femea 15p (ESP removivel)", "black")
EB = FEM_TOP + 2.5                     # fundo da PCB do ESP
add(comp(B(PIN_U[-1]-1.27, PIN_U[0]+1.27, ROW_A-1.27, ROW_A+1.27, FEM_TOP, EB),
         B(PIN_U[-1]-1.27, PIN_U[0]+1.27, ROW_B-1.27, ROW_B+1.27, FEM_TOP, EB)), "ESP32 barras macho", "black")
add(B(14.0, 65.5, G.ESP_VC-14.15, G.ESP_VC+14.15, EB, EB+PCB), "ESP32 DevKit PCB", "black")
add(B(20.0, 38.0, G.ESP_VC-9, G.ESP_VC+9, EB+PCB, EB+PCB+3.2), "ESP32 modulo (blindagem)", "metal")
add(B(59.6, 66.9, G.ESP_VC-4.45, G.ESP_VC+4.45, EB+PCB, EB+PCB+3.2), "ESP32 USB-C", "metal")
add(comp(B(58, 61, G.ESP_VC-12, G.ESP_VC-8, EB+PCB, EB+PCB+1.5), B(58, 61, G.ESP_VC+8, G.ESP_VC+12, EB+PCB, EB+PCB+1.5)),
    "ESP32 botoes EN BOOT", "metal")
print("centro do USB-C (w) =", EB + PCB + 1.6, " furo da caixa =", G.USB_W)


# --- jack P4 de painel com rosca (2,1 x 5,5), preso na parede de tras com porca
p4w = G.P4_WC
add(cq.Solid.makeCylinder(5.0, 1.5, cq.Vector(G.U1, 0, p4w), cq.Vector(1, 0, 0)), "Jack P4 aba frontal", "black")
add(cq.Solid.makeCylinder(2.75, 0.4, cq.Vector(G.U1+1.5, 0, p4w), cq.Vector(1, 0, 0)), "Jack P4 boca", "metal")
add(cq.Solid.makeCylinder(4.0, 13.0, cq.Vector(G.U1-13.0, 0, p4w), cq.Vector(1, 0, 0)), "Jack P4 rosca", "black")
nut = cq.Workplane("YZ").polygon(6, 11.5).extrude(2.5).translate((G.U1-G.WALL-2.5, 0, p4w)).val()
add(nut, "Jack P4 porca", "metal")
add(cq.Solid.makeCylinder(4.0, 3.0, cq.Vector(G.U1-16.0, 0, p4w), cq.Vector(1, 0, 0)), "Jack P4 isolante", "orange")
add(comp(B(G.U1-20.0, G.U1-16.0, -3.4, -2.6, p4w-2, p4w+2), B(G.U1-20.0, G.U1-16.0, 2.6, 3.4, p4w-2, p4w+2)),
    "Jack P4 terminais (+ pino central / - carcaca; o 3o e a chave interna)", "metal")

# --- chave KCD1-102 (3 terminais: 1b, 1 comum, 1a)
sv, sw = G.SW_V, G.SW_WC
add(B(52.0, 67.0, sv-8.0, sv+8.0, sw-4.5, sw+4.5), "Chave KCD1-102 corpo (16 x 9)", "black")
add(B(70.0, 72.5, sv-9.0, sv+9.0, sw-6.0, sw+6.0), "Chave KCD1-102 moldura (18 x 12)", "black")
add(comp(*[B(46.5, 52.0, sv+dv-0.4, sv+dv+0.4, sw-2.4, sw+2.4) for dv in (-4.5, 0.0, 4.5)]), "Chave terminais 1b / 1 / 1a", "metal")
SW_COM, SW_OUT = (47.0, sv, sw), (47.0, sv-4.5, sw)    # comum <- P4 (+) ; 1b -> fusivel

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
add(wire([P4_P, (48, -6, 29), (46, sv, 29), SW_COM], F), "Fio P4+ -> chave (comum)", "red")
add(wire([SW_OUT, (44, sv-4.5, 24), (43, VA, 9), (41, VA, WF), (16, VA, WF), (FUSE_U[1], FUSE_V, FUSE_W)], F), "Fio chave -> fusivel", "red")
add(wire([(FUSE_U[0], FUSE_V, FUSE_W), (-14, XIN_P[1], 12), (XIN_P[0], XIN_P[1], 12), (XIN_P[0], XIN_P[1], TOP+0.6)], F),
    "Fio fusivel -> XL4015 IN+", "red")
add(wire([P4_N, (48, 4, 20), (45, -12, 12), (41.5, VB, 7.5), (41, VB, WF),
          (-8, VB, WF), (-12, -20, 12), (XIN_N[0], XIN_N[1], 12), (XIN_N[0], XIN_N[1], TOP+0.6)], F), "Fio P4- -> XL4015 IN-", "wblack")
add(wire([(XOUT_P[0], XOUT_P[1], TOP+0.6), (XOUT_P[0], XOUT_P[1], 12), (-73, XOUT_P[1]+1.5, 12), (UA, -23, WF), (UA, WA, WF),
          (TP, WA, WF), (TP, 45.5, 9.5), (TP, pv1+3.5, 12), (TP, pv1+0.6, 12)], F), "Fio XL4015 OUT+ -> PCA V+ (6 V)", "red")
add(wire([(XOUT_N[0], XOUT_N[1], TOP+0.6), (XOUT_N[0], XOUT_N[1], 14), (-71, XOUT_N[1]-2.5, 14), (UB, -23, WF), (UB, WB, WF),
          (TN, WB, WF), (TN, pv1+3.5, 12), (TN, pv1+0.6, 12)], F), "Fio XL4015 OUT- -> PCA GND", "wblack")

SIGCOL = {"GND": "wblack", "OE": "white", "SCL": "yellow", "SDA": "blue", "VCC": "orange", "V+": "red"}
DTOP = TOP + 16.5
for i, nm in enumerate(PCA_ORDER):
    j = PERF_ORDER.index(nm)
    h = TOP + 7 + 1.7*i
    add(wire([(HDR_U, HDR_V[i], TOP+0.3), (HDR_U, HDR_V[i], h), (PH_U, PERF_HDR_V[j], h), (PH_U, PERF_HDR_V[j], TOP+0.3)], S),
        f"Fio {nm} (PCA -> placa ilhada, soldado)", SIGCOL[nm])
add(comp(*[Cy(PH_U, v, TOP, TOP+0.3, 1.8) for v in PERF_HDR_V]), "Placa ilhada ilhas dos 6 fios do PCA", "gold")
# trilhas na placa ilhada (fio soldado por cima/baixo): barra 6p -> pinos do ESP
TGT = {"SCL": (PIN_U[13], ROW_A, "D22"), "SDA": (PIN_U[10], ROW_A, "D21"), "OE": (PIN_U[4], ROW_A, "D4"),
       "GND": (PIN_U[1], ROW_A, "GND"), "VCC": (PIN_U[0], ROW_A, "3V3"), "V+": (PIN_U[0], ROW_B, "VIN")}
for j, nm in enumerate(PERF_ORDER):
    ut, vt, pin = TGT[nm]; v = PERF_HDR_V[j]; wt = TOP + T/2
    vend = vt + 1.6 if vt < v else vt - 1.6
    add(wire([(PH_U + 1.4, v, wt), (ut, v, wt), (ut, vend, wt)], T), f"Ligacao placa {nm} -> ESP {pin}", SIGCOL[nm])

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
