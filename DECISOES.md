# Braço SETA (ESP32) — decisões de projeto, versão por versão

Projeto de Erick (UFMT, grupo SETA): braço robótico simples de 6 servos, separado do BIMO, baseado no
"DIY Arduino robot arm" da FABRI, com identidade visual SETA. Este documento registra **o que mudou em cada
versão e por quê**, para servir de histórico do repositório. Medidas em mm, salvo indicação.

> Fonte de cada decisão: pedidos do Erick, docstrings dos scripts `fontes_cad/caixa/gerar_base_vNN.py`
> e verificações rodadas (interferência, validade de sólido, STL estanque). Onde algo não foi medido, está marcado
> como **[ESTIMADO]**.

## 0. Visão geral

| Parte | Estado |
|---|---|
| Mecânica do braço (peças FABRI) | modelo original em `mecanica/modelo_original/`; STLs das peças em `mecanica/stl_pecas/` |
| Base nova (caixa eletrônica + tampa) | v1 a v13; **v13 é a mais recente** |
| Tampa da garra | `mecanica/garra/tampa_garra_v1.step` |
| Firmware | v1 (sliders), v2 (cinemática inversa, calibração, pegar-e-levar), port ESP8266 |
| Testes com o braço real | **não feitos**; firmware só testado em simulador/PC |

Sistema de coordenadas dos scripts da caixa: `u` = ao longo do comprimento (traseira = +u, frente/UFMT = −u),
`v` = lateral (lado do logo SETA = −v, lado da ventilação = +v), `w` = altura. A saída é rotacionada para as
**mesmas coordenadas do modelo original** (Y para cima), então encaixa direto no Fusion.

## 1. Base nova — histórico por versão

### v1 (base original gerada, `original_v1/`)
- Substitui a base cilíndrica com 4 pés em X da FABRI e **tira o Arduino Uno** do modelo (entra ESP32 + PCA9685).
- Caixa 154 × 112 × 52,5 mm (tampa 3,5 mm), mesma altura total da base original, para a mesa giratória
  assentar no mesmo nível.
- Dentro: servo MG996R da cintura preso por 2 nervuras; bolsos para ESP32, conversor e PCA9685.
- Parede traseira: abertura do USB do ESP32, furo para jack DC e recorte para chave KCD1.
- 4 orelhas de fixação (furo Ø5,5), ventilação, rasgo na tampa para o chicote dos servos.
- Parafusos: 6 × M3 para a tampa e 4 × M3 nas abas do servo. Impressão: PETG, caixa com a abertura para cima.

### v2 a v6 (`v2_a_v6/`)
Evoluções iniciais, arquivos `caixa_v2_tunel`, `caixa_v3_usbc`, `caixa_v4_usbc`, `caixa_v5_reforco`, `caixa_v6_logos`.
Os nomes indicam: v2 túnel para os fios, v3/v4 recorte do USB-C, v5 reforço estrutural, v6 logos. **O detalhe de cada
passo não foi documentado**; os scripts de cada uma estão em `fontes_cad/caixa_v2_a_v6/`.

### v7 — hastes cônicas, logos separados, PCA e regulador trocados
- Furo da chave com o tamanho do **corpo** da chave (antes era o da moldura, e a chave passava reto).
- **Hastes (bosses) da tampa coladas na parede**, com a base em cone de 45° até a parede: não chegam ao fundo e
  imprimem **sem suporte**. (Pedido: hastes soltas da borda, em forma cônica.)
- PCA9685 e regulador **trocaram de lado**; PCA fica no lado da ventilação e o rasgo da tampa acompanha o PCA.
- Bolsos do PCA e do regulador nas medidas reais da época (63 × 26 e 54,5 × 24,5 mm).
- P4 fêmea com borne: furo para o cano + berço com rasgo para abraçadeira.
- Trilho no fundo com presilhas guiando os fios (chave → regulador → PCA; ESP → PCA).
- **Logos em peças separadas** (rebaixo na parede + peça para encaixar/colar): SETA só com letras soltas embutidas;
  UFMT em duas versões (placa com o logo ou letras soltas). Logos vetorizados com potrace + shapely (`logos.py`).
- Decisão: **manter o XL4015** (não trocar por outro regulador).

### v8 — placa ilhada 4 × 6 cm
- O bolso do ESP32 dá lugar ao bolso da **placa ilhada 4 × 6 cm** (perfboard) onde o ESP e o resto são soldados.
- Removida a presilha entre os bolsos: passa o cabo do servo da base.
- Montagem eletrônica completa em STEP (`montagem_eletronica.step`): componentes e fios.
- Conclusão da revisão: placa ilhada é a melhor forma de montar (soldar em vez de jumpers soltos).

### v9 — sem regulador (fonte de 6 V / 5 A direta)
- Regulador removido (Erick ia comprar fonte de 6 V 5 A).
- Trilho com **canaletas de encaixe**: os fios entram por pressão e ficam presos pelas abas.
- Hastes com base em **cone oblíquo** (sem suporte).
- Versão atual salva e enviada antes da mudança, a pedido.

### v10 — revisão técnica (engenheiro mecânico + computação)
Críticas atendidas no CAD (medidas marcadas `[MEDIR]` no script eram estimativas):
- Chave: parede rebaixada por dentro para a espessura de painel (trava de pressão).
- PCA e placa ilhada **parafusados** (furo-guia nos calços, nos furos das placas).
- ESP deslocado para longe dos parafusos da placa; USB-C oval na vertical (folga de altura).
- Hastes da tampa entram 2,5 mm na parede e recebem **inserto M3 a quente**.
- Batente atrás do corpo da P4 (o plugue não empurra o adaptador para dentro).
- Canaletas calculadas pelo **diâmetro externo do fio**.
- Tampa 5 mm com lábio de encaixe, nervura circular, **rebaixo para anel de PTFE** sob a mesa giratória, rasgo de
  cabos chanfrado e 2 âncoras de abraçadeira para os cabos dos servos.

### v11 — volta o regulador
- XL4015 de volta no lado −v (logo SETA), parafusado; trilho do fundo encurtado; ventilação na tampa sobre o regulador.
- **Atenção elétrica:** o XL4015 é *step-down*. Para sair 6 V a fonte precisa ter pelo menos ~2 V a mais
  (decisão: **fonte chaveada 12 V / 3 A**, plugue 5,5 × 2,1 mm). Não funciona com fonte de 6 V.

### v12 — medidas reais (1ª rodada) + componentes escolhidos
Componentes definidos: chave **KCD1-102** (3 terminais), **Jack P4 de painel com rosca**, fonte 12 V 3 A.
- PCA 59 × 22 e XL4015 51 × 21 (bolsos refeitos); PCA girado para os canais 0–3 ficarem perto do rasgo da tampa;
  sem batente do lado dos pinos em ângulo.
- XL4015 preso pelos 2 furos em diagonal (com colunas).
- P4 de painel com rosca (sem berço).
- Entregues STLs orientados para impressão (caixa com o piso na mesa, tampa de cabeça para baixo).

### v12_1 e v12_2 — ajustes de medida
- **v12_1:** furo da P4 em 8,2 mm (Erick mediu a rosca em 0,8 cm).
- **v12_2:** furo da chave 16,2 × 9,2 mm (medidas passadas na época). **Essa versão foi corrigida logo depois** — as medidas
  estavam erradas; o Erick foi avisado para **parar a impressão da v12_2**.

### v13 — placa ilhada 5 × 7 cm + medidas corrigidas (versão atual)
Medidas corrigidas pelo Erick e conferidas na internet:

| Peça | Medida do Erick | Referência pesquisada | Usado na caixa |
|---|---|---|---|
| PCA9685 | 62,5 × 25,5 | 62,5 × 25,4 (Adafruit) | bolso 63,5 × 26,5 |
| XL4015 | 53 × 24, furos a 8 mm da ponta | 54 × 23 × 15, 2 parafusos de 3 mm | bolso 55 × 25; furos M3 |
| Chave KCD1 | moldura 21 × 15, corpo 19 × 12 | recorte padrão 21,2 × 15 | furo 19,2 × 13; parede rebaixada para 1,5 |
| Jack P4 | rosca 10 mm, frente 14 mm | DC-022: rosca 10–11 mm | furo Ø11 |

Decisões:
- Caixa passa de 154 × 112 para **163 × 130 mm**: cresce 9 mm para trás e 18 mm na largura (simétrico, o braço continua
  centralizado). Com as orelhas: 163 × 166 mm na mesa; cabe em impressora de 220 mm. Altura 51 mm; tampa 163 × 130 × 11 mm.
- Placa ilhada **5 × 7 cm (18 colunas × 24 linhas)**; ESP nas colunas B e L, linhas 10–24, USB-C para a parede traseira;
  diodo, capacitor e resistor na frente (linhas 1–5); colunas M–R livres. Calços dos cantos de 3,5 mm.
- Caixa **não encosta** na tampa (interferência 0,0 mm³); componentes só tocam onde é intencional (fios e calços).
- Bug corrigido na exportação: dois calços Ø6,0 ficavam tangentes ao lábio dos bolsos e geravam malha não estanque;
  `STANDOFF_D` reduzido para 5,6 e todos os STLs ficaram estanques.
- Pendência: **ainda não impressa/testada**.

## 2. Decisões elétricas (valem para v11 em diante)

| Item | Decisão | Motivo |
|---|---|---|
| Fonte | 12 V / 3 A chaveada, plugue 5,5 × 2,1 mm | XL4015 é step-down; precisa de ≥ ~9 V na entrada |
| Regulador | XL4015 ajustado para 6,0 V **antes** de ligar servos | evitar queimar servos |
| Fusível | 4 A na entrada do regulador | proteção |
| Capacitor no PCA | 1000 µF no borne V+ | picos dos servos |
| Proteção do ESP | diodo Schottky 1N5819 (V+ → VIN) + 470 µF no VIN | brownout/reset do ESP pelos picos |
| OE do PCA | pull-up de 10 kΩ para 3V3 | saídas desligadas durante o boot |
| Pinos | SDA = D21, SCL = D22, OE = D4, VCC → 3V3, V+ → VIN | `D1` é TX da serial no ESP32, evitar |
| Montagem | placa ilhada soldada | melhor que jumpers soltos |
| Jack P4 de painel (3 pinos) | ver `mecanica/base_nova/v12/imagens` e o desenho da placa | pinagem a confirmar com multímetro; ver `docs/CIRCUITO.md` |

Observação sobre a P4 com 3 pinos: dois contatos são do positivo/negativo e o terceiro é o contato de chaveamento do
jack; a ligação usada está no desenho de montagem. **Conferir com multímetro antes de ligar** (a pinagem varia por fabricante).

## 3. Decisões de impressão

- Caixa com o **piso na mesa**; tampa **de cabeça para baixo**; sem suporte (cones ≤ 45°).
- Trilho dos fios com abertura de 75% do diâmetro externo do fio (o fio entra por pressão).
- Insertos M3 de latão a quente: furo 4,0 mm, profundidade 6,5 mm **[ESTIMADO]** — testar com o seu inserto.
- Material sugerido: PETG, 3–4 perímetros, 20–25% de preenchimento.
- Logos em peças separadas: SETA em letras soltas; UFMT em placa ou letras.

## 4. Firmware

| Versão | Pasta | O que faz |
|---|---|---|
| v1 | `firmware/v1_braco_esp32` | Wi-Fi próprio (`BracoESP32`), página web com sliders por junta, poses salvas e sequência |
| v2 | `firmware/v2_braco_esp32` e `firmware/v2_ik_braco_esp32_ik` | v1 + desenho do braço em 3 vistas, calibração, cinemática (XYZ), pontos ensinados, pegar-e-levar |
| ESP8266 | `firmware/esp8266` | port da v2 para NodeMCU (SDA = D2, SCL = D1, OE = D5) |
| Tema | `firmware/tema_seta` | página web com a identidade SETA (v1 e v2) |

Cinemática (`kin.h`): deslocamento do ombro 13,8 mm, altura do ombro 97,5 mm, braço 120,0, antebraço 119,7,
punho até o centro dos dedos 119,2; cinemática inversa com cotovelo para cima e garra sempre para baixo;
calibração por `q = qA + k·(s − sA)`.

**Ordem dos canais (corrigida na v3 do firmware):** nas versões v1 e v2 os motores 4 e 5 estavam numerados em ordem
diferente da montagem física (canal 3 = inclinação, canal 4 = giro, mas na montagem o giro vem antes da inclinação).
O `braco_esp32_ik_v3` já usa a ordem física, motor N no canal N-1: 0 base, 1 ombro, 2 cotovelo, **3 giro do punho**,
**4 inclinação do punho**, 5 garra. A ordem das linhas da tabela `CFG` não mudou (o resto do código usa `J_PUNHO = 3`
e `J_GIRO = 4`); só a coluna do canal. **Ainda não testado no braço real**, e a calibração padrão **não é calibração
real**. A tabela de servos em `docs/CIRCUITO.md` segue essa mesma ordem.

## 5. Pendências e valores a confirmar `[MEDIR]`

1. Espaçamento dos furos de montagem do PCA (55,9 × 19) e furos de canto da placa ilhada 5 × 7 (65 × 45) — estimados.
2. Posição dos furos do XL4015 (~8 mm da ponta).
3. Diâmetro do inserto M3 e profundidade; diâmetro externo real do fio (2,3 mm assumido); diâmetro do anel de PTFE.
4. Altura da pilha ESP + placa para o USB-C (hole 14 × 11 oval).
5. Espessura de painel da chave (1,5 mm assumido).
6. Pinos do ESP32 DevKit com fileiras a 25,4 mm (conferir com a placa).
7. Imprimir a v13, montar e testar; só então testar o firmware com o braço.
8. Firmware: confirmar no braço real a ordem dos canais dos motores 4 e 5 (já corrigida na v3) e calibrar de verdade.
9. Documento do Fusion **não foi salvo** (só uma vez, na v8, a pedido).

## 6. Como regenerar

```bash
pip install cadquery trimesh shapely numpy cairosvg pillow psd-tools potracer
cd fontes_cad/caixa
python gerar_base_v13.py ../out13 --logos    # caixa, tampa e logos (STEP + STL)
python montagem_v13.py ../out13              # montagem eletronica (STEP)
python exportar_impressao_v13.py ../out13/impressao   # STLs orientados + checagem de malha
python desenho_placa_5x7.py                  # desenho de soldagem da placa ilhada (PNG na pasta atual)
```

`logos.py` lê o PSD do SETA e o PNG da UFMT de `mecanica/logo/fontes/`; os SVGs vetorizados estão em `mecanica/logo/`.
Os scripts de interferência (`interf*.py`) e os de versões antigas foram guardados como estão e podem ter caminhos de quando rodaram.
