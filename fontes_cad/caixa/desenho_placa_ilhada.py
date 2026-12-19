"""Desenho de montagem da placa ilhada 4 x 6 cm (14 x 20 furos), vista de CIMA (lado dos componentes).
Linha 1 = lado da frente (chegam os 6 fios do PCA); linha 20 = lado de tras (USB-C do ESP).
Coluna A = lado do regulador/logo SETA; coluna N = lado da ventilacao."""
import cairosvg

COLS = "ABCDEFGHIJKLMN"; NR = 20
P = 34                 # pixels por furo (2,54 mm)
OX, OY = 330, 250      # canto do primeiro furo
def xy(c, r):          # c = 'A'..'N', r = 1..20
    return OX + COLS.index(c)*P, OY + (r-1)*P
S = []
def t(x, y, s, size=15, color="#222", w="normal", anchor="start"):
    S.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{w}" text-anchor="{anchor}">{s}</text>')
def line(a, b, color, width=5, dash=None, op=1.0):
    (x1, y1), (x2, y2) = a, b
    d = f' stroke-dasharray="{dash}"' if dash else ''
    S.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" stroke-linecap="round" opacity="{op}"{d}/>')
def path(holes, color, width=5, dash="10 6"):
    pts = [xy(c, r) for c, r in holes]
    for a, b in zip(pts[:-1], pts[1:]): line(a, b, color, width, dash)

# placa
bw, bh = 40.0/2.54*P, 60.0/2.54*P
mx = (bw - 13*P)/2; my = (bh - 19*P)/2
S.append(f'<rect x="{OX-mx}" y="{OY-my}" width="{bw}" height="{bh}" rx="10" fill="#d9b27a" stroke="#8a6a3a" stroke-width="2"/>')
for cx, cy in ((OX-mx+2.5/2.54*P, OY-my+2.5/2.54*P), (OX-mx+bw-2.5/2.54*P, OY-my+2.5/2.54*P),
               (OX-mx+2.5/2.54*P, OY-my+bh-2.5/2.54*P), (OX-mx+bw-2.5/2.54*P, OY-my+bh-2.5/2.54*P)):
    S.append(f'<circle cx="{cx}" cy="{cy}" r="9" fill="#fff" stroke="#8a6a3a" stroke-width="2"/>')
# contorno do ESP32 (por cima das barras femea)
ex0, ex1 = xy('A', 1)[0] + 0.55*P, xy('N', 1)[0] - 0.65*P
ey0, ey1 = xy('A', 1)[1] - 0.3*P, xy('A', 20)[1] + 1.9*P
S.append(f'<rect x="{ex0}" y="{ey0}" width="{ex1-ex0}" height="{ey1-ey0}" rx="6" fill="none" stroke="#333" stroke-width="2.5" stroke-dasharray="8 6"/>')
t((ex0+ex1)/2, ey1 + 2.3*P, "tracejado = contorno do ESP32 DevKit (30 pinos) encaixado por cima; a antena fica no lado da linha 1", 13, "#555", "normal", "middle")
S.append(f'<rect x="{(ex0+ex1)/2-0.9*P}" y="{ey1+0.05*P}" width="{1.8*P}" height="{1.1*P}" fill="#bbb" stroke="#555"/>')
t((ex0+ex1)/2, ey1 + 1.55*P, "USB-C  (vira para a parede de tras)", 14, "#333", "bold", "middle")

# trilhas por baixo (fio estanhado / solda)  -- desenhadas antes dos furos
RED, BLK, ORG, WHT, BLU, YEL = "#e03131", "#222", "#f08c00", "#999", "#1c7ed6", "#e6b800"
path([('A', 6), ('A', 20)], RED)                       # VIN
path([('A', 20), ('C', 20)], RED, 7, None)             # ponte VIN
path([('A', 1), ('A', 2)], RED, 7, None)               # V+ -> anodo
path([('C', 1), ('C', 19)], BLK)                        # GND
path([('B', 19), ('C', 19)], BLK, 7, None)
path([('H', 1), ('H', 20)], ORG)                        # VCC -> 3V3
path([('H', 20), ('L', 20)], ORG, 7, None)
path([('I', 1), ('I', 16)], WHT)                        # OE -> D4
path([('I', 16), ('L', 16)], WHT, 7, None)
path([('J', 1), ('J', 10)], BLU)                        # SDA -> D21
path([('J', 10), ('L', 10)], BLU, 7, None)
path([('K', 1), ('K', 7)], YEL)                         # SCL -> D22
path([('K', 7), ('L', 7)], YEL, 7, None)

# furos
for c in COLS:
    for r in range(1, NR+1):
        x, y = xy(c, r)
        S.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#c8963e" stroke="#7a5a2a" stroke-width="1.2"/><circle cx="{x}" cy="{y}" r="2.6" fill="#fff"/>')
# barras femea 15 pinos
for c in ("B", "L"):
    x, y0 = xy(c, 6); _, y1 = xy(c, 20)
    S.append(f'<rect x="{x-0.45*P}" y="{y0-0.45*P}" width="{0.9*P}" height="{y1-y0+0.9*P}" fill="#111" opacity="0.82" rx="3"/>')
    for r in range(6, 21):
        xx, yy = xy(c, r); S.append(f'<circle cx="{xx}" cy="{yy}" r="4" fill="#666"/>')
ESQ = ["EN","VP","VN","D34","D35","D32","D33","D25","D26","D27","D14","D12","D13","GND","VIN"]
DIR = ["D23","D22","TX0","RX0","D21","D19","D18","D5","TX2","RX2","D4","D2","D15","GND","3V3"]
USED = {"VIN": RED, "GND": BLK, "3V3": ORG, "D4": "#666", "D21": BLU, "D22": "#b38f00"}
for i, r in enumerate(range(6, 21)):
    x, y = xy('B', r); nm = ESQ[i]
    t(OX - mx - 10, y + 5, nm, 13, USED.get(nm, "#999"), "bold" if nm in USED else "normal", "end")
    x, y = xy('L', r); nm = DIR[i]
    t(OX + bw - mx + 10, y + 5, nm, 13, USED.get(nm, "#999"), "bold" if nm in USED else "normal", "start")

# componentes (por cima)
ax, ay = xy('A', 2); bx, by = xy('A', 6)
line((ax, ay), (bx, by), "#555", 3)
S.append(f'<rect x="{ax-9}" y="{ay+0.9*P}" width="18" height="{2.2*P}" fill="#222" rx="5"/>')
S.append(f'<rect x="{ax-9}" y="{ay+2.75*P}" width="18" height="6" fill="#ddd"/>')
cx, cy = xy('C', 19); dx, dy = xy('C', 20)
S.append(f'<rect x="{cx+8}" y="{cy-12}" width="{3.1*P}" height="{P+24}" fill="#1f3a93" rx="10" opacity="0.9"/>')
t(cx + 8 + 1.55*P, cy + 0.6*P, "470 µF", 13, "#fff", "bold", "middle")
line((cx, cy), (cx+10, cy), "#555", 3); line((dx, dy), (dx+10, dy), "#555", 3)
t(dx - 12, dy + 5, "+", 18, RED, "bold", "end")
hx, hy = xy('H', 13); ix, iy = xy('I', 13)
S.append(f'<rect x="{hx-4}" y="{hy-9}" width="{P+8}" height="18" fill="#d8c3a0" stroke="#7a5a2a" rx="8"/>')
for k, col in enumerate(("#a52a2a", "#111", "#f08c00")):
    S.append(f'<rect x="{hx+8+k*7}" y="{hy-9}" width="3" height="18" fill="{col}"/>')
# chegada dos 6 fios do PCA (linha 1, vem de fora da placa)
ARR = [('A', "V+", RED), ('C', "GND", BLK), ('H', "VCC", ORG), ('I', "OE", WHT), ('J', "SDA", BLU), ('K', "SCL", YEL)]
for c, nm, col in ARR:
    x, y = xy(c, 1)
    line((x, y), (x, y - 2.3*P), col, 7)
    S.append(f'<circle cx="{x}" cy="{y}" r="8" fill="none" stroke="{col}" stroke-width="3.5"/>')
    t(x, y - 2.55*P, nm, 14, col if nm != "OE" else "#666", "bold", "middle")
t(xy('G', 1)[0], OY - 3.4*P, "6 fios vindos do PCA9685 (ilhas da ponta: V+ VCC SDA SCL OE GND)", 16, "#222", "bold", "middle")

# letras das colunas (margem de baixo) e numeros das linhas (margem da esquerda)
for c in COLS:
    x, _ = xy(c, NR)
    t(x, OY + 19*P + 27, c, 14, "#5a3d12", "bold", "middle")
for r in range(1, NR+1):
    _, y = xy('A', r)
    t(OX - 22, y + 5, str(r), 12, "#5a3d12", "bold", "middle")
# legenda
LX, LY = OX + bw + 150, OY - 20
leg = [
 ("Lado de CIMA (componentes). Furos: colunas A-N, linhas 1-20.", None),
 ("", None),
 ("Componentes (por cima):", "b"),
 ("• Barra femea 15 pinos: B6 a B20 e L6 a L20", None),
 ("• Diodo 1N5819: anodo A2, catodo (faixa) A6", None),
 ("• Capacitor 470 µF 10 V: + em C20, - em C19 (deitado)", None),
 ("• Resistor 10 kΩ (em pe): H13 e I13", None),
 ("", None),
 ("Ligacoes por baixo (fio estanhado ou ponte de solda):", "b"),
 ("— V+ (A1) -> anodo do diodo (A2)", RED),
 ("— VIN: A6 ate A20, ponte A20-B20-C20", RED),
 ("— GND: C1 ate C19, ponte C19-B19", BLK),
 ("— VCC: H1 ate H20, ponte H20 ... L20 (3V3)", ORG),
 ("— OE: I1 ate I16, ponte I16 ... L16 (D4)", "#888"),
 ("— SDA: J1 ate J10, ponte J10 ... L10 (D21)", BLU),
 ("— SCL: K1 ate K7, ponte K7-L7 (D22)", "#b38f00"),
 ("", None),
 ("Atencao:", "b"),
 ("• Uma trilha nao pode encostar na vizinha", None),
 ("  (B e C ficam lado a lado, cuidado com a solda).", None),
 ("• Solde tudo ANTES de encaixar o ESP: ele cobre", None),
 ("  a placa inteira.", None),
 ("• Antes de encaixar o ESP: meça VIN-GND = 5,6 V", None),
 ("  (6 V menos o diodo) e 3V3 sem curto com GND.", None),
]
y = LY
for s, st in leg:
    if st == "b": t(LX, y, s, 16, "#111", "bold")
    elif st: t(LX, y, s, 15, st if st != BLK else "#111", "bold")
    else: t(LX, y, s, 15, "#333")
    y += 27
W, H = int(LX + 560), int(OY + bh + 110)
t(W/2, 40, "Placa ilhada 4 x 6 cm — onde soldar cada coisa (vista de cima)", 24, "#111", "bold", "middle")
t(OX - mx - 60, OY - my - 12, "lado do regulador", 13, "#777", "normal", "middle")
t(OX + bw - mx + 60, OY - my - 12, "lado da ventilacao", 13, "#777", "normal", "middle")
t(xy('G', 1)[0], OY - 4.3*P, "FRENTE DA CAIXA (lado do PCA)", 14, "#777", "bold", "middle")
svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="DejaVu Sans, Arial"><rect width="100%" height="100%" fill="#fff"/>' + "".join(S) + '</svg>'
cairosvg.svg2png(bytestring=svg.encode(), write_to="placa_ilhada_montagem.png")
print(W, H)
