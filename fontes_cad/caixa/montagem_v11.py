"""
Montagem da eletronica dentro da caixa v11 (com regulador XL4015, fusivel na entrada, protecao do VIN) (modelos simplificados + fios).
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
import gerar_base_v11 as G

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
# --- XL4015 (no bolso do lado -v), entrada no lado +u, saida no lado -u
xu0, xu1 = -68.25, -13.75; xv0, xv1 = -37.5, -13.0; xvc = (xv0+xv1)/2
add(B(xu0, xu1, xv0, xv1, PAD, TOP), "XL4015 placa", "pcb_blue")
add(B(-56, -44, xvc-6, xvc+6, TOP, TOP+8), "XL4015 indutor", "black")
fins = [B(-41+3*k, -40+3*k, xvc-8, xvc+8, TOP, TOP+13) for k in range(5)]
add(comp(B(-41, -27, xvc-8, xvc+8, TOP, TOP+2), *fins), "XL4015 dissipador", "heat")
add(comp(Cy(-23, -29.0, TOP, TOP+10, 8), Cy(-60.5, -29.0, TOP, TOP+10, 8)), "XL4015 capacitores", "black")
add(B(-31, -26, -16.5, -14, TOP, TOP+10), "XL4015 trimpot (ajustar 6,0 V)", "tblue")
XIN_P, XIN_N = (-15.5, -29.5), (-15.5, -21.0)
XOUT_P, XOUT_N = (-66.5, -29.5), (-66.5, -21.0)
add(comp(*[Cy(u, v, TOP, TOP+0.6, 3.2) for (u, v) in (XIN_P, XIN_N, XOUT_P, XOUT_N)]), "XL4015 pads IN/OUT", "metal")
for (hu, hv) in [((G.BUCK_U[0]+G.BUCK_U[1])/2+su*G.BUCK_HOLES[0]/2, (G.BUCK_V[0]+G.BUCK_V[1])/2+sv_*G.BUCK_HOLES[1]/2) for su in (-1,1) for sv_ in (-1,1)]:
    add(Cy(hu, hv, TOP, TOP+1.8, 4.5), f"Parafuso M2,5 XL4015 ({hu:.0f},{hv:.0f})", "metal")

# --- PCA9685 (no bolso do lado +v)
pu0, pu1, pv0, pv1 = -68.5, -5.5, 13.3, 38.7
add(B(pu0, pu1, pv0, pv1, PAD, TOP), "PCA9685 placa", "pcb_purple")
add(B(-44, -37, 24, 30, TOP, TOP+1.5), "PCA9685 chip", "black")
CH_U = [-14.0 - 2.54*i for i in range(16)]
add(B(CH_U[-1]-1.27, CH_U[0]+1.27, 13.6, 21.2, TOP, TOP+2.5), "PCA9685 barra dos servos (16 canais)", "black")
add(comp(*[B(u-0.32, u+0.32, v-0.32, v+0.32, TOP+2.5, TOP+8.5) for u in CH_U for v in (15.0, 17.6, 20.2)]),
    "PCA9685 pinos servos", "gold")
add(B(-42, -32, 31.2, 38.7, TOP, TOP+10), "PCA9685 borne V+ GND (V+ no lado -u... confira a serigrafia)", "tblue")
add(Cy(-24, 33.0, TOP, TOP+18, 10), "Capacitor 1000uF 16V (no borne)", "capblue")
HDR_U = -6.5
HDR_V = [26.0 - 6.35 + 2.54*i for i in range(6)]   # GND, OE, SCL, SDA, VCC, V+ (centrada no lado curto)
add(B(HDR_U-1.27, HDR_U+1.27, HDR_V[0]-1.27, HDR_V[-1]+1.27, TOP, TOP+2.5), "PCA9685 barra lateral", "black")
add(B(HDR_U-1.27, HDR_U+1.27, HDR_V[0]-1.27, HDR_V[-1]+1.27, TOP+2.5, TOP+16.5), "Conector 6 vias housing unico (lado PCA)", "black")
add(comp(*[B(u-1.27, u+1.27, 30.9, 38.5, TOP+2.5, TOP+16.5) for u in CH_U[:6]]).translate(cq.Vector(0, -17.3, 0)), "Conectores dos servos (canais 0-5)", "black")

# --- placa ilhada 4x6 + ESP32 DevKit 30 pinos (removivel em barras femea)
bu0, bu1, bv0, bv1 = 4.5, 64.5, 11.0, 51.0
add(B(bu0, bu1, bv0, bv1, PAD, TOP), "Placa ilhada 4x6 cm", "perf")
holes = [Cy(bu0+1.27+2.54*i, bv0+1.27+2.54*j, TOP-0.01, TOP+0.05, 1.6)
         for i in range(23) for j in range(15)]
add(comp(*holes), "Placa ilhada ilhas", "gold")
PH_U = 10.0
PERF_HDR_V = [20.0 + 2.54*i for i in range(6)]   # barra da placa ilhada (entre as fileiras do ESP)
PERF_ORDER = ["SCL", "SDA", "OE", "GND", "VCC", "V+"]   # ordem da barra da placa ilhada (v crescente)
PCA_ORDER = ["GND", "OE", "SCL", "SDA", "VCC", "V+"]
add(B(PH_U-1.27, PH_U+1.27, PERF_HDR_V[0]-1.27, PERF_HDR_V[-1]+1.27, TOP, TOP+2.5), "Placa ilhada barra macho 6p", "black")
add(B(PH_U-1.27, PH_U+1.27, PERF_HDR_V[0]-1.27, PERF_HDR_V[-1]+1.27, TOP+2.5, TOP+16.5), "Conector 6 vias housing unico (lado placa)", "black")
# protecao do VIN e pull-up do OE (na placa ilhada)
add(Cy(9.5, 40.5, TOP, TOP+11, 6.3), "Capacitor 470uF 10V no VIN", "capblue")
add(cq.Solid.makeCylinder(1.35, 5.2, cq.Vector(18.0, 47.5, TOP+1.4), cq.Vector(1, 0, 0)), "Diodo Schottky 1N5819 (V+ -> VIN)", "black")
add(cq.Solid.makeCylinder(0.9, 6.0, cq.Vector(30.0, 47.5, TOP+1.0), cq.Vector(1, 0, 0)), "Resistor 10k pull-up OE -> 3V3", "capblue")
for (hu, hv) in [(G.ESP_U[0]+G.PERF[0]/2+su*G.PERF_HOLES[0]/2, G.ESP_V[0]+G.PERF[1]/2+sv_*G.PERF_HOLES[1]/2) for su in (-1,1) for sv_ in (-1,1)]:
    add(Cy(hu, hv, TOP, TOP+1.8, 4.5), f"Parafuso M2,5 placa ilhada ({hu:.0f},{hv:.0f})", "metal")
for (hu, hv) in [((G.PCA_U[0]+G.PCA_U[1])/2+su*G.PCA_HOLES[0]/2, (G.PCA_V[0]+G.PCA_V[1])/2+sv_*G.PCA_HOLES[1]/2) for su in (-1,1) for sv_ in (-1,1)]:
    add(Cy(hu, hv, TOP, TOP+1.8, 4.5), f"Parafuso M2,5 PCA ({hu:.0f},{hv:.0f})", "metal")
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

# --- P4 femea com borne (no berco)
p4w = G.P4_WC
add(cq.Solid.makeCylinder(5.5, 13.0, cq.Vector(57.0, 0, p4w), cq.Vector(1, 0, 0)), "P4 femea cano", "black")
add(cq.Solid.makeCylinder(3.2, 0.6, cq.Vector(70.0, 0, p4w), cq.Vector(1, 0, 0)), "P4 femea boca", "metal")
add(B(37.0, 57.0, -7.0, 7.0, p4w-7.0, p4w+7.0), "P4 femea corpo", "black")
add(B(29.5, 37.0, -6.5, 6.5, p4w-4.0, p4w+6.0), "P4 femea borne", "tgreen")
add(comp(Cy(33.7, -2.5, p4w+6.0, p4w+6.8, 4), Cy(33.7, 2.5, p4w+6.0, p4w+6.8, 4)), "P4 parafusos do borne", "metal")

# --- chave KCD1
sv, sw = G.SW_V, G.SW_WC
add(B(52.0, 67.0, sv-9.5, sv+9.5, sw-6.5, sw+6.5), "Chave KCD1 corpo", "black")
add(B(70.0, 72.5, sv-10.5, sv+10.5, sw-7.5, sw+7.5), "Chave KCD1 moldura", "black")
add(comp(B(46.5, 52.0, sv-3.9, sv-3.1, sw-2.4, sw+2.4), B(46.5, 52.0, sv+3.1, sv+3.9, sw-2.4, sw+2.4)), "Chave terminais", "metal")
SW_A, SW_B = (47.0, sv+3.5, sw), (47.0, sv-3.5, sw)    # A: vem da P4 (+) ; B: vai para o XL4015 IN+

# --- servo da base (referencia de espaco)
add(comp(B(-30.6, 10.1, -9.9, 9.9, 9.5, 47.0), B(-37.5, 16.9, -9.9, 9.9, 38.0, 40.5)), "Servo MG996R da base (referencia)", "servo")

# ======================= FIOS =======================
F = G.RAIL_WIRE_D; S = 1.6; T = 0.9; SERVO = 2.2
P4_P, P4_N = (29.5, -2.5, 24.0), (29.5, 2.5, 24.0)
add(wire([P4_P, (27.5, -2.5, 24), (27.5, -2.5, 33), (36, -15, 32), (44, sv+3.5, 28), SW_A], F), "Fio P4+ -> chave", "red")
WF = G.FLOOR + F/2      # fio deitado no fundo, dentro das canaletas
OFF = F/2 + 0.1
VA, VB = -28.0 - OFF, -28.0 + OFF   # pistas no fundo (+ por fora, - por dentro)
UA, UB = -77.0 - OFF, -77.0 + OFF   # pistas na parede da frente
WA, WB = 46.1 + OFF, 46.1 - OFF     # pistas na parede +v
FUSE_V, FUSE_W, FUSE_U = -32.6, G.FLOOR + 4.0, (-10.0, 14.0)  # porta-fusivel em linha na entrada (12 V: 4 A)
add(cq.Solid.makeCylinder(4.0, FUSE_U[1]-FUSE_U[0], cq.Vector(FUSE_U[0], FUSE_V, FUSE_W), cq.Vector(1, 0, 0)), "Porta-fusivel em linha (entrada, 4 A com fonte 12 V)", "black")
TP, TN = -34.5, -39.5   # entradas do borne do PCA (V+, GND)
add(wire([SW_B, (44, sv-3.5, 24), (43, VA, 9), (41, VA, WF), (16, VA, WF), (FUSE_U[1], FUSE_V, FUSE_W)], F), "Fio chave -> fusivel", "red")
add(wire([(FUSE_U[0], FUSE_V, FUSE_W), (-12, XIN_P[1], 12), (XIN_P[0], XIN_P[1], 12), (XIN_P[0], XIN_P[1], TOP+0.6)], F),
    "Fio fusivel -> XL4015 IN+", "red")
add(wire([P4_N, (27, 2.5, 24), (26, 2.5, 36), (31, -8, 38.5), (33, VB, 36), (29, VB, 14), (27, VB, WF),
          (-8, VB, WF), (-11, -25, 12), (XIN_N[0], XIN_N[1], 12), (XIN_N[0], XIN_N[1], TOP+0.6)], F), "Fio P4- -> XL4015 IN-", "wblack")
add(wire([(XOUT_P[0], XOUT_P[1], TOP+0.6), (XOUT_P[0], XOUT_P[1], 12), (-73, -29, 12), (UA, -23, WF), (UA, WA, WF),
          (TP, WA, WF), (TP, 42.0, 12), (TP, 38.9, 12)], F), "Fio XL4015 OUT+ -> PCA V+ (6 V)", "red")
add(wire([(XOUT_N[0], XOUT_N[1], TOP+0.6), (XOUT_N[0], XOUT_N[1], 14), (-71, -21, 14), (UB, -23, WF), (UB, WB, WF),
          (TN, WB, WF), (TN, 42.0, 12), (TN, 38.9, 12)], F), "Fio XL4015 OUT- -> PCA GND", "wblack")

SIGCOL = {"GND": "wblack", "OE": "white", "SCL": "yellow", "SDA": "blue", "VCC": "orange", "V+": "red"}
DTOP = TOP + 16.5
for i, nm in enumerate(PCA_ORDER):
    j = PERF_ORDER.index(nm)
    h = DTOP + 3 + 1.8*i
    add(wire([(HDR_U, HDR_V[i], DTOP), (HDR_U, HDR_V[i], h), (PH_U, PERF_HDR_V[j], h), (PH_U, PERF_HDR_V[j], DTOP)], S),
        f"Jumper {nm} (PCA -> placa ilhada)", SIGCOL[nm])
# trilhas na placa ilhada (fio soldado por cima/baixo): barra 6p -> pinos do ESP
TGT = {"SCL": (PIN_U[13], ROW_A, "D22"), "SDA": (PIN_U[10], ROW_A, "D21"), "OE": (PIN_U[4], ROW_A, "D4"),
       "GND": (PIN_U[1], ROW_A, "GND"), "VCC": (PIN_U[0], ROW_A, "3V3"), "V+": (PIN_U[0], ROW_B, "VIN")}
for j, nm in enumerate(PERF_ORDER):
    ut, vt, pin = TGT[nm]; v = PERF_HDR_V[j]; wt = TOP + T/2
    vend = vt + 1.6 if vt < v else vt - 1.6
    add(wire([(PH_U + 1.4, v, wt), (ut, v, wt), (ut, vend, wt)], T), f"Ligacao placa {nm} -> ESP {pin}", SIGCOL[nm])

# cabos dos servos (barra dos servos agora no lado -v do PCA, v = 15..20)
add(wire([(10.1, 0, 13), (36, 0, 13), (39.5, 0, 13), (39.5, 11.0, 13), (1, 11.0, 13), (0.5, 12.5, 40),
          (CH_U[0], 16.3, 40), (CH_U[0], 17.6, 34), (CH_U[0], 17.6, DTOP)], SERVO), "Cabo servo base -> canal 0", "brown")
for i in range(1, 6):
    ue = -58.0 - (i - 3)*3.2
    add(wire([(CH_U[i], 17.6, DTOP), (CH_U[i], 17.6, DTOP + 10), (ue, 26.0, 50), (ue, 26.0, 62)], SERVO),
        f"Cabo servo canal {i} (sobe pela tampa)", "brown")

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    assy.save(f"{out}/montagem_eletronica.step")
    print("ok", len(assy.children), "partes")
