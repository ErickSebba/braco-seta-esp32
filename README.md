# Braço SETA — braço robótico com cinemática inversa no ESP32

Braço robótico simples de 6 servos da equipe SETA (UFMT), separado do BIMO e baseado no
"DIY Arduino Robot Arm" da FABRI, com identidade visual SETA. Um **ESP32** faz a cinemática direta e
inversa, a calibração guiada, os pontos ensinados e a tarefa **"pegar e levar"**, tudo operado por uma
página web servida pelo próprio ESP32 (Wi-Fi em modo ponto de acesso). A base do braço foi redesenhada
como uma caixa eletrônica impressa em 3D, gerada por scripts paramétricos.

![Página de controle servida pelo ESP32, com o braço nas vistas 3/4, lateral e de cima (pose de exemplo)](docs/imagens/pagina-de-controle.png)

> **Estado do projeto**
> - **A versão atual da caixa é a v13** (tag `caixa-v13`). Ela **ainda não foi impressa nem montada**.
> - **Não imprima a v12.2**: as medidas dela estavam erradas e a v13 a corrige.
> - O firmware **nunca foi testado com o braço real**, só em simulador/PC.

## Versões da caixa (base nova)

Cada versão é um commit com tag anotada. As pastas ficam em `mecanica-e-firmware-v1/base_nova/`.

| Versão | Tag | O que mudou | Status |
|---|---|---|---|
| v1 | — | Substitui a base cilíndrica da FABRI; sem Arduino Uno (entram ESP32 + PCA9685); 154 × 112 × 52,5 mm | histórica |
| v2 a v6 | — | Túnel de fios, recorte USB-C, reforço, logos (o detalhe de cada passo não foi documentado) | histórica |
| v7 | `caixa-v7` | Hastes cônicas sem suporte, logos em peças separadas, PCA e regulador trocados de lado | superada |
| v8 | `caixa-v8` | Bolso para placa ilhada 4 × 6 cm e montagem eletrônica em STEP | superada |
| v9 | `caixa-v9` | Sem regulador (fonte de 6 V direta), canaletas de encaixe para os fios | superada |
| v10 | `caixa-v10` | Revisão técnica: insertos M3, anel de PTFE, PCA e placa parafusados | superada |
| v11 | `caixa-v11` | Volta o XL4015; exige fonte 12 V / 3 A | superada |
| v12 | `caixa-v12` | Medidas reais (1ª rodada), chave KCD1-102 e jack P4 de painel; STLs de impressão | superada |
| v12.1 | `caixa-v12.1` | Furo da P4 em 8,2 mm | superada |
| v12.2 | `caixa-v12.2` | Furo da chave 16,2 × 9,2 mm — **medidas erradas** | **não imprimir; corrigida pela v13** |
| **v13** | `caixa-v13` | Placa ilhada 5 × 7 cm, medidas corrigidas, caixa 163 × 130 mm | **atual — ainda não impressa** |

O histórico completo de decisões, versão por versão, está em [DECISOES.md](DECISOES.md).

## Documentação

- [DECISOES.md](DECISOES.md): o que mudou em cada versão e por quê, decisões elétricas e de impressão, pendências.
- [docs/CIRCUITO.md](docs/CIRCUITO.md): montagem elétrica da v13 (diagrama, ligações, mapa da placa ilhada, cuidados e checklist antes de ligar).
- [docs/2026-10-18_braco-seta-firmware.md](docs/2026-10-18_braco-seta-firmware.md): documentação completa do firmware e da página.

## Lista de materiais (BOM)

Itens citados no [DECISOES.md](DECISOES.md); quantidades não registradas lá não foram preenchidas.

| Item | Observação |
|---|---|
| ESP32 DevKit | USB-C voltado para a parede traseira da caixa |
| Driver de servos PCA9685 | bolso de 63,5 × 26,5 mm na v13 |
| Servos: 3 × MG996R (canais 0 a 2) e 3 × micro servo 9 g (canais 3 a 5) | o da cintura vai preso por nervuras na caixa; ver [docs/CIRCUITO.md](docs/CIRCUITO.md) |
| Regulador XL4015 (step-down) | ajustar para 6,0 V **antes** de ligar os servos |
| Fonte chaveada 12 V / 3 A | plugue 5,5 × 2,1 mm |
| Jack P4 de painel com rosca | furo Ø11 na v13 |
| Chave KCD1-102 (3 terminais) | furo 19,2 × 13 mm na v13 |
| Placa ilhada 5 × 7 cm | 18 colunas × 24 linhas, soldada |
| Fusível 4 A | na entrada do regulador |
| Capacitor 1000 µF | no borne V+ do PCA |
| Diodo Schottky 1N5819 e capacitor 470 µF | proteção do ESP (V+ → VIN; 470 µF no VIN) |
| Resistor 10 kΩ | pull-up do OE do PCA para 3V3 |
| Parafusos M3 e insertos M3 de latão | tampa e fixações |
| Anel de PTFE | sob a mesa giratória (diâmetro a medir) |
| Abraçadeiras | prendem os cabos dos servos |

## Pinagem

| Sinal | Pino |
|---|---|
| SDA (I2C) | D21 |
| SCL (I2C) | D22 |
| OE do PCA9685 | D4 (com pull-up de 10 kΩ para 3V3) |
| VCC do PCA | 3V3 |
| V+ (servos) | VIN do ESP, via 1N5819 |

`D1` é o TX da serial no ESP32 e deve ser evitado. Na versão ESP8266 (NodeMCU): SDA = D2, SCL = D1, OE = D5.
Os canais do PCA seguem a ordem física do braço (motor N no canal N-1) na pasta `braco_esp32_ik_v3`.

**Jack P4 de 3 pinos:** a pinagem varia por fabricante. Confira com multímetro antes de ligar.

## Como imprimir

- **Orientação:** caixa com o piso na mesa; tampa de cabeça para baixo; sem suporte (cones de até 45°).
  Os STLs de cada versão já orientados estão em `base_nova/vN/impressao/` (v12 em diante).
- **Material sugerido:** PETG, 3 a 4 perímetros, 20 a 25% de preenchimento.
- **Insertos M3 de latão a quente:** furo de 4,0 mm e profundidade de 6,5 mm **[ESTIMADO]** — teste com o seu inserto.
- **Logos:** peças separadas; SETA em letras soltas; UFMT em placa ou em letras.
- **Mesa de impressão:** a caixa com as orelhas ocupa 163 × 166 mm e cabe em impressora de 220 mm.

## Como regenerar os modelos

Os scripts em [fontes_cad/](fontes_cad/) são geradores paramétricos em CadQuery. Para a v13:

```bash
pip install cadquery trimesh shapely numpy cairosvg pillow psd-tools potracer
cd fontes_cad/caixa
python gerar_base_v13.py ../out13 --logos              # caixa, tampa e logos (STEP + STL)
python montagem_v13.py ../out13                        # montagem eletrônica (STEP)
python exportar_impressao_v13.py ../out13/impressao    # STLs orientados + checagem de malha
python desenho_placa_5x7.py                            # desenho de soldagem da placa ilhada (PNG)
```

`logos.py` lê o PSD do SETA em `mecanica-e-firmware-v1/logo/fontes/` e o PNG da UFMT (`ufmt-logo.png`), que
**não está no repositório** por ser material de terceiros: coloque-o na mesma pasta. Os scripts de interferência
(`interf*.py`) e os de versões antigas foram guardados como estão e podem ter caminhos de quando rodaram.

## O que o firmware faz

- **Cinemática (`kin.h`):** direta e inversa com a garra sempre apontando para baixo, e o
  mapeamento entre ângulo de servo e ângulo de junta. Medidas do CAD: ombro a 97,5 mm da mesa,
  braço de 120,0 mm, antebraço de 119,7 mm e punho até os dedos de 119,2 mm.
- **Movimento (`motion.h`, `tasks.h`):** rampa de velocidade nas juntas, trajetória em linha reta e
  a sequência pegar e levar entre dois pontos ensinados, com altura de aproximação.
- **Calibração em 8 passos:** pela página, com esquadro e nível, para corrigir a montagem dos servos.
- **Página web (`pagina.html`):** desenho do braço em três vistas, sliders por junta, movimento em
  XYZ com passo ajustável, pontos ensinados, tarefa e calibração.
- **Hardware:** ESP32 Dev Module, driver de servos PCA9685 (I2C) e servos MG996R.

A cinemática foi validada no PC antes de ir para o braço: a pose do CAD dá a mesma posição da
ponta que o Fusion 360, e a ida e volta da cinemática inversa erra menos de 0,001 mm em 2082 pontos.

## Como rodar o firmware

1. Abra `firmware-v2-v3-e-testes/braco_esp32_ik_v3/braco_esp32_ik/braco_esp32_ik.ino` na Arduino IDE,
   com a placa **ESP32 Dev Module** e a biblioteca **Adafruit PWM Servo Driver**.
2. Grave, conecte o celular ou o computador na rede Wi-Fi criada pelo braço e abra
   http://192.168.4.1.
3. Siga o roteiro de teste do `LEIA-ME.md` da mesma pasta: ligar os servos, calibrar, testar o
   movimento em XYZ, ensinar os pontos e só então rodar a tarefa.

Se algo não funcionar, os sketches de `testes_braco_esp32/testes/` isolam cada parte em ordem
(I2C com o PCA9685, servos pela serial, partida com Wi-Fi e controle pela página).

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `mecanica-e-firmware-v1/base_nova/` | caixa e tampa em STEP/STL por versão (`v7` a `v13`, `v12_1`, `v12_2`, `v2_a_v6`, `original_v1`) |
| `mecanica-e-firmware-v1/stl_pecas/` | STLs das peças do braço |
| `mecanica-e-firmware-v1/garra/` | tampa da garra |
| `mecanica-e-firmware-v1/imagens/`, `logo/` | imagens de cinemática e da v1; logos e fontes do logo SETA |
| `mecanica-e-firmware-v1/firmware/` | primeira versão do firmware (sliders) |
| `firmware-v2-v3-e-testes/braco_esp32_ik_v3/` | versão final do firmware com cinemática inversa |
| `firmware-v2-v3-e-testes/braco_esp32_ik_v2/` | versão anterior |
| `firmware-v2-v3-e-testes/testes_braco_esp32/` | testes por partes (T1 a T4) |
| `firmware-v2-v3-e-testes/tema_seta/` | páginas com a identidade visual SETA |
| `firmware-v2-v3-e-testes/BraçoEsp/firmware/` | firmwares anteriores, versão para ESP8266 e a pasta `pc_camera` |
| `fontes_cad/` | scripts CadQuery que geram a caixa e a montagem, e logs de verificação |
| `docs/` | documentação do firmware, circuito da v13 e histórico |
| `DECISOES.md` | o que mudou em cada versão e por quê |

A mecânica parte do braço "DIY Arduino Robot Arm" (FABRI creator), cujo modelo não é distribuído aqui.

## Pendências

1. **Imprimir a v13, montar e testar**; só então testar o firmware com o braço.
2. Medir (marcados `[MEDIR]` no script): espaçamento dos furos do PCA (55,9 × 19) e da placa ilhada 5 × 7 (65 × 45), ambos estimados; posição dos furos do XL4015 (~8 mm da ponta); diâmetro e profundidade do inserto M3; diâmetro externo real do fio (2,3 mm assumido); diâmetro do anel de PTFE; altura da pilha ESP + placa para o USB-C; espessura de painel da chave (1,5 mm assumida); pinos do ESP32 DevKit (fileiras a 25,4 mm).
3. Calibrar o braço de verdade: a calibração padrão **não é calibração real**.
4. O `DECISOES.md` registra a ordem dos canais dos motores 4 e 5 como não corrigida, mas a pasta
   `braco_esp32_ik_v3` já traz os canais na ordem física. Confirmar no braço real.
5. O documento do Fusion não foi salvo (só uma vez, na v8).
