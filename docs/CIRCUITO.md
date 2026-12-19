# Circuito do braço SETA (ESP32)

Descrição da montagem elétrica da caixa **v13** (placa ilhada 5 × 7 cm). Fonte dos dados: scripts
`fontes_cad/caixa/montagem_v13.py` e `desenho_placa_5x7.py` e o histórico em [DECISOES.md](../DECISOES.md).

> **Estado:** projetado e modelado em CAD; **ainda não soldado nem testado**. Confira cada item com o multímetro
> antes de ligar os servos.

## 1. Diagrama de blocos

```mermaid
flowchart LR
    FONTE["Fonte 12 V 3 A<br/>plugue 5,5 x 2,1 mm"] --> P4["Jack P4 de painel"]
    P4 -- "+" --> CHAVE["Chave KCD1-102"]
    CHAVE --> FUS["Fusivel em linha"]
    FUS --> XL["XL4015<br/>step-down, saida 6,0 V"]
    P4 -- "-" --> XL
    XL -- "6 V" --> PCAV["PCA9685<br/>borne V+ / GND<br/>cap. 1000 uF"]
    PCAV --> SERVOS["6 servos<br/>canais 0 a 5"]
    PCAV -- "6 fios: V+ GND VCC OE SDA SCL" --> PLACA["Placa ilhada 5 x 7"]
    PLACA -- "V+ -> diodo -> VIN<br/>VCC -> 3V3, GND" --> ESP["ESP32 DevKit<br/>30 pinos"]
    PLACA -- "SDA D21, SCL D22, OE D4" --> ESP
```

## 2. Lista de ligações

### 2.1 Potência (fios grossos)

| # | De | Para | Observação |
|---|---|---|---|
| 1 | Fonte 12 V (+) | P4 (+) | plugue normalmente centro-positivo; confirmar na etiqueta da fonte |
| 2 | P4 (+) | Chave, terminal comum | KCD1-102 tem 3 terminais |
| 3 | Chave (saída) | Fusível em linha | no vão do trilho do fundo |
| 4 | Fusível | XL4015 IN+ | |
| 5 | P4 (−) | XL4015 IN− | |
| 6 | XL4015 OUT+ | PCA9685 borne V+ | pelo trilho: fundo do lado −v, parede da frente |
| 7 | XL4015 OUT− | PCA9685 borne GND | idem |
| 8 | Capacitor 1000 µF | no borne V+/GND do PCA9685 | respeitar a polaridade |

### 2.2 Sinal e alimentação do ESP (6 fios dupont do PCA9685 para a placa ilhada)

| Sinal | Ilha no PCA9685 | Coluna na placa ilhada | Vai para o ESP32 |
|---|---|---|---|
| V+ (6 V) | V+ | B1 | via diodo 1N5819 → pino **VIN** |
| GND | GND | D1 | pino **GND** |
| VCC (3,3 V) | VCC | H1 | pino **3V3** |
| OE | OE | I1 | **D4** (GPIO4) |
| SDA | SDA | J1 | **D21** (GPIO21) |
| SCL | SCL | K1 | **D22** (GPIO22) |

### 2.3 Servos no PCA9685

| Canal | Junta | Servo |
|---|---|---|
| 0 | Base | MG996R (cabo pelo túnel da nervura) |
| 1 | Ombro | MG996R |
| 2 | Cotovelo | MG996R |
| 3 | Giro do punho | 9 g |
| 4 | Punho (inclinação) | 9 g |
| 5 | Garra | 9 g |

Os canais 1 a 5 sobem pelo rasgo da tampa. Os canais 3 e 4 seguem a ordem física da montagem
(motor 4 = giro no canal 3; motor 5 = inclinação no canal 4), que é a ordem do firmware `braco_esp32_ik_v3`. O
[DECISOES.md](../DECISOES.md) ainda registra essa ordem como pendente; ela não foi testada no braço real.

## 3. Placa ilhada 5 × 7 cm (18 colunas A–R × 24 linhas, linha 1 = frente)

![Mapa de soldagem da placa ilhada](../mecanica-e-firmware-v1/base_nova/v13/placa_ilhada_5x7_montagem.png)

Componentes (lado de cima):

| Componente | Posição |
|---|---|
| Barra fêmea de 15 pinos (esquerda do ESP) | B10 a B24 |
| Barra fêmea de 15 pinos (direita do ESP) | L10 a L24 |
| Diodo Schottky 1N5819, deitado | ânodo em A1, cátodo (faixa) em A5 |
| Capacitor 470 µF 10 V, em pé | + em C4, − em D4 |
| Resistor 10 kΩ, em pé (pull-up OE → 3V3) | H3 e I3 |
| Livres | colunas M–R e linhas 1–4 |

Trilhas por baixo (fio estanhado ou ponte de solda):

| Rede | Caminho | Destino |
|---|---|---|
| V+ | chega em B1, ponte B1–A1 | ânodo do diodo |
| VIN | A5 até A24, ponte A24–B24 | pino VIN do ESP (e capacitor: ponte A5–B5–C5–C4) |
| GND | D1 até D23, ponte D23–C23–B23 | pino GND do ESP (e − do capacitor em D4) |
| VCC | H1 até H24, ponte H24…L24 | pino 3V3 do ESP (e resistor em H3) |
| OE | I1 até I20, ponte I20…L20 | D4 do ESP (e resistor em I3) |
| SDA | J1 até J14, ponte J14…L14 | D21 |
| SCL | K1 até K11, ponte K11–L11 | D22 |

Posição do ESP32 DevKit de 30 pinos nas barras (conferir com a sua placa; a pinagem varia por fabricante):

- Barra B (B10 → B24): EN, VP, VN, D34, D35, D32, D33, D25, D26, D27, D14, D12, D13, GND, VIN.
- Barra L (L10 → L24): D23, D22, TX0, RX0, D21, D19, D18, D5, TX2, RX2, D4, D2, D15, GND, 3V3.
- O USB-C do ESP fica virado para a parede de trás da caixa.
- Não ligue nada ao `D1` (GPIO1 = TX da serial). Evite também D0, D2, D3, D12 e D15 como saídas.

## 4. Montagem na caixa (render)

![Montagem eletrônica vista de cima](../mecanica-e-firmware-v1/base_nova/v13/imagens/montagem_v13_topo.png)

O STEP da montagem completa (componentes e fios) está em `mecanica-e-firmware-v1/base_nova/v13/montagem_eletronica_v13.step`.

## 5. Lista de materiais (eletrônica)

| Qtd | Item | Valor / observação |
|---|---|---|
| 1 | ESP32 DevKit 30 pinos | pinos em fileiras a 25,4 mm (conferir) |
| 1 | PCA9685 16 canais | 62,5 × 25,5 mm (medido) |
| 1 | XL4015 step-down | 53 × 24 mm (medido); ajustar para 6,0 V |
| 1 | Placa ilhada | 5 × 7 cm, 18 × 24 furos |
| 1 | Fonte chaveada | 12 V 3 A, plugue 5,5 × 2,1 mm |
| 1 | Jack P4 de painel com rosca | 3 pinos; rosca 10 mm, frente 14 mm |
| 1 | Chave KCD1-102 | moldura 21 × 15, corpo 19 × 12 mm |
| 1 | Porta-fusível em linha | ver nota abaixo sobre o valor |
| 1 | Diodo Schottky 1N5819 | V+ → VIN |
| 1 | Capacitor 1000 µF | borne V+ do PCA9685 |
| 1 | Capacitor 470 µF 10 V | no VIN da placa ilhada |
| 1 | Resistor 10 kΩ | pull-up OE → 3V3 |
| 3 | Servo MG996R | canais 0, 1, 2 |
| 3 | Micro servo 9 g | canais 3, 4, 5 |
| 2 | Barras fêmea de 15 pinos | para o ESP |
| — | Fios dupont, fio de cobre estanhado, solda, abraçadeiras | |

> **Nota sobre o fusível:** o script da montagem cita fusível de **5 A** no cabeçalho e **4 A** no porta-fusível do modelo;
> a decisão registrada no projeto foi **4 A**. Como a fonte é de 3 A (já limita a corrente), o fusível serve só para o fio;
> confirme o valor antes de comprar.

## 6. Cuidados de energia

1. Ajuste o XL4015 para **6,0 V antes** de ligar qualquer servo (meça a saída sem carga).
2. O XL4015 é *step-down*: com a fonte de 12 V funciona; **não** ligue uma fonte de 6 V na entrada.
3. GND de tudo junto (fonte, XL4015, PCA9685, ESP).
4. **Não plugue o USB do computador com a chave ligada** (o ESP pode ser alimentado por dois lados); desligue a chave para gravar.
5. O diodo Schottky entre V+ e VIN e o capacitor de 470 µF protegem o ESP contra queda de tensão e reset (*brownout*) nos picos dos servos.
6. O pull-up de 10 kΩ no OE mantém as saídas do PCA9685 desligadas enquanto o ESP inicia.

## 7. Checklist antes de ligar

Antes de encaixar o ESP:
- [ ] Nenhuma trilha encosta na vizinha (cuidado com A/B e C/D).
- [ ] Continuidade V+ → diodo → VIN e ausência de curto VIN–GND.
- [ ] Sem curto entre 3V3 e GND.
- [ ] Com a fonte ligada e **sem o ESP**: VIN–GND ≈ 5,6 V (6 V menos a queda do diodo).

Depois de encaixar o ESP e antes dos servos:
- [ ] O ESP liga e cria a rede Wi-Fi `BracoESP32`.
- [ ] O I²C enxerga o PCA9685.

Servos:
- [ ] Braço na posição de repouso (90° em tudo) antes de ligar os servos.
- [ ] Ligar um servo por vez e observar o consumo.

## 8. O que ainda não foi confirmado

- Pinagem real do jack P4 de 3 pinos (varia por fabricante): confirmar com multímetro.
- Posição dos furos de montagem do PCA9685 e da placa ilhada (estimados no CAD).
- Altura do conjunto ESP + placa e a folga do USB-C na parede.
- Nenhuma medição de corrente com o braço real.
