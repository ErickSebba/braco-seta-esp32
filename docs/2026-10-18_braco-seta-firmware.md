# Braço SETA (ESP32 / ESP8266) — documentação completa do firmware e da página

> Documento de passagem para continuar os **testes de código e de componentes** em outro chat.
> Contém: o que existe, como cada parte funciona, ligações, como gravar, estado dos testes,
> um roteiro de diagnóstico e, no final, **o código completo de todos os arquivos**.
> Os mesmos arquivos estão no zip `firmware_completo.zip` (três pastas de sketch prontas para o Arduino IDE).

---

## 1. Visão geral

Braço robótico de 6 servos (3× MG996R + 3× micro 9g) controlado por um ESP32 (ou ESP8266) através de um
**PCA9685** (driver PWM de 16 canais, I²C). O microcontrolador cria **a própria rede Wi‑Fi** e serve uma
**página web** (celular) que comanda o braço. Não precisa de internet nem de roteador.

| Pasta | Placa | O que faz | Estado |
|---|---|---|---|
| `braco_esp32` | ESP32 DevKit | **v1** — sliders por junta, poses salvas e sequência | compila (esp32 3.0.7) |
| `braco_esp32_ik` | ESP32 DevKit | **v2** — v1 + desenho do braço em 3 vistas, calibração, cinemática (XYZ), pontos ensinados e "pegar e levar" | compila (esp32 3.0.7), testada só em simulador |
| `braco_esp8266_ik` | NodeMCU (ESP8266) | v2 adaptada para ESP8266 | compila (esp8266 3.1.2), testada só em simulador |

**Nenhuma versão foi testada ainda com o braço real.** Tudo foi verificado com: testes de unidade no PC
(cinemática e sequência), compilação com os pacotes oficiais e a página rodando no navegador contra um
simulador da API.

---

## 2. Hardware e ligações

### 2.1 Componentes
- ESP32 DevKit (30 pinos) — ou NodeMCU ESP8266 "Ver 0.1" enquanto o ESP32 não chega
- PCA9685 (placa azul 16 canais) — 63 × 26 mm
- Conversor DC‑DC **XL4015** (5 A) — 54,5 × 24,5 mm — saída regulada em **6,0 V**
- Entrada P4 fêmea com borne (fonte 7–12 V) → chave liga/desliga → XL4015
- Servos: canal 0 Base (MG996R), 1 Ombro (MG996R), 2 Cotovelo (MG996R), 3 Punho (9g), 4 Giro do punho (9g), 5 Garra (9g)

### 2.2 Ligação — ESP32 DevKit (`braco_esp32` e `braco_esp32_ik`)
| ESP32 | Liga em |
|---|---|
| **D21** (GPIO21) | PCA9685 **SDA** |
| **D22** (GPIO22) | PCA9685 **SCL** |
| **3V3** | PCA9685 **VCC** (lógica) |
| **D4** (GPIO4) | PCA9685 **OE** (opcional; HIGH desliga as saídas) |
| **GND** | GND do PCA9685 **e** do conversor (todos juntos) |
| **VIN** | 6,0 V do XL4015 (ver 2.4) |

PCA9685: borne **V+** ← 6,0 V do XL4015 (alimenta os servos). Capacitor 470–1000 µF no V+.

⚠ No ESP32 **D1 = GPIO1 = TX da serial**: não ligar nada. Evitar também D0, D2, D3, D12, D15.

### 2.3 Ligação — NodeMCU ESP8266 (`braco_esp8266_ik`)
| NodeMCU | Liga em |
|---|---|
| **D2** (GPIO4) | PCA9685 SDA |
| **D1** (GPIO5) | PCA9685 SCL |
| **3V3** | PCA9685 VCC |
| **D5** (GPIO14) | PCA9685 OE (opcional) |
| **GND** | GND comum |
| **VIN** | 6,0 V |

Evitar D3, D4 e D8 (pinos de boot).

### 2.4 Energia — cuidados
- Regular o XL4015 para **6,0 V antes** de ligar servos.
- VIN do ESP32 aceita 6 V (regulador AMS1117 da placa), mas os picos dos servos podem derrubar a tensão
  e **resetar o ESP (brownout)**. Mínimo: capacitor 470–1000 µF perto do VIN. Ideal: um segundo conversor
  pequeno de 5 V só para o ESP, saindo da entrada 7–12 V.
- **Não plugar o USB com a chave ligada** (algumas placas não têm diodo entre USB e VIN).
- GND de tudo junto.

---

## 3. Como gravar (Arduino IDE)

### ESP32 (`braco_esp32_ik`)
1. *Arquivo → Preferências → URLs adicionais*: `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
2. *Gerenciador de Placas*: instalar **esp32 by Espressif Systems**.
3. *Gerenciar Bibliotecas*: instalar **Adafruit PWM Servo Driver Library** (e *Adafruit BusIO* se pedir).
4. Abrir `braco_esp32_ik/braco_esp32_ik.ino` (as outras abas abrem sozinhas; não renomear a pasta).
5. Placa **ESP32 Dev Module**; porta COM; *Carregar*. Se travar em `Connecting...`, segurar **BOOT**.
6. Monitor Serial 115200: `Wi-Fi: BracoESP32  IP: 192.168.4.1`. Celular: rede **BracoESP32**, senha **braco1234**, abrir **http://192.168.4.1**.

### ESP8266 (`braco_esp8266_ik`)
Igual, com a URL `https://arduino.esp8266.com/stable/package_esp8266com_index.json`, pacote **esp8266 by ESP8266
Community**, placa **NodeMCU 1.0 (ESP-12E Module)**. Rede **BracoESP8266**.

Uso de memória medido na compilação: ESP32 v2 = 77% flash / 14% RAM; ESP8266 v2 = 30% flash / 40% RAM.

---

## 4. Arquitetura do firmware (v2)

```
celular (página)  ──HTTP GET /api/...──►  ESP32
                                           ├─ rotas HTTP  (braco_esp32_ik.ino)
                                           ├─ calibração / pontos (memória flash)
                                           ├─ Sequencer (tasks.h): linha reta, pegar-e-levar
                                           ├─ cinemática (kin.h): FK / IK
                                           ├─ rampa das juntas (motion.h)
                                           └─ PCA9685 (I²C) ──► 6 servos
```

Laço principal (`loop`, a cada 20 ms = 50 Hz):
1. `server.handleClient()` — atende a página.
2. `seq.update(...)` — se há uma sequência rodando, calcula o próximo ponto e novos alvos das juntas.
3. Para cada junta, `J[i].step(dt, escala)` aproxima o ângulo atual do alvo respeitando a velocidade máxima;
   se mudou, escreve o pulso no PCA9685.

### 4.1 `motion.h` — rampa de velocidade (igual na v1 e v2)
- `JointCfg`: nome, canal, limites (graus de servo), home, pulso em 0° e 180° (µs), velocidade máx. (°/s).
- `Joint`: `cur` (ângulo atual), `tgt` (alvo), `on` (com torque). `step()` anda no máximo `maxDps × escala × dt`
  por passo → movimento suave. `pulseUs()` converte 0..180° em 500..2500 µs.
- `Player` (só v1): toca a lista de poses em ordem, esperando chegar + pausa.

### 4.2 `kin.h` — cinemática
**Sistema do robô (mm):** origem no eixo da base na altura da mesa; **x** frente (lado da garra/logo UFMT),
**y** esquerda, **z** cima.

**Ângulos (°):** `q0` base (0 = frente, + = esquerda) · `q1` ombro, ângulo do braço com a horizontal (90 = em pé) ·
`q2` cotovelo relativo ao braço (0 = alinhado, negativo dobra para baixo) · `q3` punho relativo ao antebraço.
Direção da garra no plano: `phi = q1+q2+q3`; **garra para baixo = −90°**.

**Medidas (Fusion):** ombro a `a = 13,8` mm à frente do eixo e `h1 = 97,5` mm acima da mesa;
`L1 = 120,0` (ombro→cotovelo), `L2 = 119,7` (cotovelo→eixo do punho), `L3 = 119,2` (punho→centro entre as pontas dos dedos).
Verificação: com os ângulos da pose do CAD, a FK dá a mesma ponta que o Fusion (203,1 / 151,1 mm).

**FK:** `r = a + L1·cos q1 + L2·cos(q1+q2) + L3·cos(phi)`, `z = h1 + L1·sin q1 + L2·sin(q1+q2) + L3·sin(phi)`,
`x = r·cos q0`, `y = r·sin q0`.

**IK com garra para baixo (`ikDown`)**: `q0 = atan2(y,x)`; o punho fica `L3` acima da ponta;
resolve o 2R (ombro→punho) com `D = (dx²+dz²−L1²−L2²)/(2·L1·L2)`, `q2 = −acos(D)` (cotovelo para cima),
`q1 = atan2(dz,dx) − atan2(L2·sin q2, L1+L2·cos q2)`, `q3 = −90 − q1 − q2`. Retorna falso se fora do alcance.
Testado: ida e volta com erro < 0,001 mm em 2082 pontos.

**Calibração (`JointCal`)**: cada servo recebe comando `s` (0..180) e a junta gira `q = qA + k·(s − sA)`.
`fromTwo(s1,q1,s2,q2)` calcula `k` (com sinal) a partir de dois pontos medidos.

**Limitação mecânica:** o servo de **giro do punho vem antes** da inclinação. Com a garra para baixo, o giro fica fixo no
neutro e quem orienta os dedos é a base: os dedos sempre abrem perpendiculares à direção do braço.

### 4.3 `tasks.h` — movimentos e "pegar e levar"
- `ArmIface`: o que a sequência precisa do braço (`atTarget`, `tcp`, `moveTcp`, `setGrip`). No firmware é a struct `BracoReal`.
- `Sequencer`: lista de até 16 passos:
  - `ST_LIN` — linha reta até um ponto (recalcula a IK a cada 20 ms, perfil *smoothstep*; velocidade em mm/s);
  - `ST_JNT` — vai até o ponto pelo caminho das juntas (deslocamentos longos);
  - `ST_GRIP` — abre/fecha a garra e espera; `ST_WAIT` — espera.
- `buildPickPlace(A, B, h)`: abrir → ir por cima de A (JNT) → descer reto → fechar → subir → ir por cima de B → descer → soltar → subir.

### 4.4 `braco_esp32_ik.ino` — rotas, calibração, pontos
**Configuração (topo do arquivo):** rede, pinos, tabela `CFG` (limites abertos 0..180 na v2 para a calibração),
`MODEL` (medidas), caixa da base (`BOX_*`, usada para não descer em cima dela), `NPTS = 12`.

**Calibração em 8 passos** (`/api/cal/mark?p=N` grava o valor atual dos servos):
| Passo | Pose | Grava |
|---|---|---|
| 1 | braço todo em pé, garra para cima, dedos abrindo para os lados | ombro (q1=90), cotovelo (0), punho (0) e giro neutro |
| 2 | base apontando para a frente | base q0 = 0 |
| 3 | base 90° para a esquerda | base q0 = 90 |
| 4 | braço na horizontal para a frente | ombro q1 = 0 |
| 5 | braço em pé, antebraço na horizontal | cotovelo q2 = −90 |
| 6 | braço em pé, garra na horizontal | punho q3 = −90 |
| 7 / 8 | garra aberta / fechada | valores da garra |

Sem calibrar, usa um palpite (servo 90 = em pé, k = 1) só para o desenho e **bloqueia o movimento XYZ**.
Calibração e pontos ficam na flash (ESP32: `Preferences`, namespace `braco2`; ESP8266: EEPROM).

**Proteções do `moveTcp`:** recusa ponto abaixo da mesa, em cima da caixa (com margem de 15 mm), fora do alcance,
ou que exija servo fora de 0..180 — e informa qual junta ("limite do servo: Punho precisaria de 190 graus").

**API HTTP** (todas GET; respondem o estado em JSON, exceto `/api/model` e `/api/cal/*`, que respondem o modelo):
| Rota | Função |
|---|---|
| `/` | página |
| `/api/state` | estado: servos, ângulos q, ponta (x,y,z,phi), sequência, erro, pontos |
| `/api/model` | medidas, caixa, calibração (sA,qA,k por junta), valores brutos dos 8 passos, garra |
| `/api/move?j0=..j5=` | alvo de uma ou mais juntas (graus de servo) |
| `/api/speed?v=` | velocidade 5..100 % (100 % = 120 mm/s em linha reta) |
| `/api/home` `/api/engage` `/api/relax` `/api/stop` | home, liga torque, solta, para |
| `/api/jog?dx=&dy=&dz=` | move a ponta em linha reta (mm, relativo) |
| `/api/jogb?d=` | gira a base d graus mantendo raio e altura |
| `/api/movel?x=&y=&z=` | linha reta até ponto absoluto (para o futuro PC/câmera) |
| `/api/grip?c=1/0` | fecha / abre |
| `/api/pt/save?nome=` `/api/pt/del?i=` `/api/pt/go?i=&h=` | pontos ensinados |
| `/api/pick?a=&b=&h=` | pegar no ponto a e levar ao b |
| `/api/cal/mark?p=1..8` `/api/cal/reset` | calibração |

### 4.5 `pagina.html` / `pagina.h` — a página
- `pagina.h` é **cópia exata** de `pagina.html` dentro de uma *raw string* C++ (`R"HTML( ... )HTML"`).
  Ao editar a página, regenere o `pagina.h`. **Cuidado:** o comentário do topo do `pagina.h` não pode conter
  `R"HTML(` nem `*/` (foi isso que causou o erro "extended character … is not valid in an identifier").
- Tema escuro com as cores do site do SETA (`#0D2648`, `#038FFD`, `#88A5D6`, `#4ADE80`), sem fontes externas.
- **3 vistas** (canvas): 3/4, lado e cima; cinemática direta calculada no navegador com os dados de `/api/model`.
  Traço cheio = posição atual; tracejado = alvo (acompanha o slider).
- **Abas:** Juntas (sliders ±1°), Mover XYZ (jog 1/5/10/20 mm, giro da base, garra, salvar ponto),
  Tarefa (A, B, altura de aproximação), Calibração (8 passos com os sliders de cada passo).
- **Fila de envio:** um pedido por vez, só o valor mais recente de cada slider.
- **Atualização:** consulta `/api/state` a cada 0,18 s quando algo se move e 0,7 s parado; mostra "sem conexão" após 2,5 s.

### 4.6 Diferenças da versão ESP8266
`ESP8266WiFi` + `ESP8266WebServer` no lugar de `WiFi` + `WebServer`; EEPROM (assinatura + calibração + pontos) no lugar de
`Preferences`; pinos I²C D2/D1 e OE em D5; rede `BracoESP8266`. Lógica e página iguais.

---

## 5. Estado dos testes
- `kin.h` + `tasks.h`: testes de unidade no PC (FK do CAD, IK ida e volta, calibração por 2 pontos com sinais trocados,
  simulação completa do pegar‑e‑levar com rampa, ponto inalcançável gera erro) — **todos passam**.
- Compilação real: ESP32 (esp32 3.0.7, ESP32 Dev Module) e ESP8266 (esp8266 3.1.2, NodeMCU 1.0) — **sem erros**.
- Página: testada no Chromium contra um simulador da API (calibração completa, jog, pontos, tarefa) — **sem erros de JavaScript**.
- **Não testado:** placa real, PCA9685 real, servos, braço montado.

---

## 6. Roteiro de diagnóstico (para os testes de bancada)

**ESP não aparece na porta / não grava**
- Driver do chip USB (CP2102 ou CH340); cabo USB que só carrega (sem dados); segurar BOOT ao gravar (ESP32) / FLASH (ESP8266).

**ESP reinicia sozinho** (Monitor Serial mostra `Brownout detector was triggered` ou reboots)
- Queda de tensão pelos servos → capacitor 470–1000 µF no VIN e no V+ do PCA; fios de GND grossos e em estrela;
  testar primeiro **sem servos**; idealmente alimentar o ESP por um conversor separado de 5 V.

**Página avisa "PCA9685 não encontrado"** (Serial: `PCA9685 NAO encontrado`)
- SDA/SCL trocados ou nos pinos errados (ESP32: D21/D22; NodeMCU: D2/D1);
- VCC do PCA sem 3,3 V; GND não comum;
- Endereço diferente de 0x40 (jumpers A0–A5 soldados) — rodar um *I²C scanner* e ajustar `PCA_ADDR`.

**PCA encontrado mas servos não se mexem**
- Borne **V+** sem os 6 V (o VCC só alimenta a lógica);
- Pino **OE** em nível alto (se ligado): o firmware só libera ao "Ligar servos" ou ao mexer num slider;
- Servo no canal errado ou conector invertido (GND na fileira GND).

**Servo treme / zumbido nos extremos**
- Estreitar os pulsos na tabela `CFG` (ex.: 600–2400 µs) e/ou os limites min/max.

**Braço pula ao ligar**
- O firmware assume a pose home (90° em tudo). Ligar com o braço perto dela.

**Movimento XYZ bloqueado / "limite do servo"**
- Sem calibração completa o XYZ fica bloqueado; refazer o passo da junta citada; conferir se o horn não está
  montado num ângulo que deixa a junta sem curso.

---

## 7. Pontos em aberto
- Teste físico completo e medida do erro de posição (régua).
- Ajuste fino dos limites de cada junta depois da calibração.
- Versão 3 (pasta `pc_camera`): programa no PC com câmera que manda pontos via `/api/movel` e `/api/pick`.

---

## 8. Código completo

`pagina.h` não está repetido aqui: ele é a cópia exata do `pagina.html` dentro de `R"HTML( ... )HTML"` (está no zip).

## 8.1 v2 para ESP32 — pasta `braco_esp32_ik`

### braco_esp32_ik.ino
`braco_esp32_ik/braco_esp32_ik.ino`

```cpp
/*
  ==========================================================================================
  Braco ESP32 - versao 2: visualizacao, calibracao, cinematica e "pegar e levar"
  ==========================================================================================

  O QUE MUDOU EM RELACAO A VERSAO 1 (pasta braco_esp32)
  ------------------------------------------------------
  - A pagina desenha o braco em 3 vistas (lado, cima e 3/4) acompanhando os sliders.
  - CALIBRACAO guiada: voce posiciona o braco em poses conhecidas (todo em pe, base para a
    frente, ombro na horizontal...) e o ESP32 aprende a relacao entre o comando de cada servo
    e o angulo real da junta. Fica salva na memoria.
  - CINEMATICA: com a calibracao, o ESP32 sabe onde esta a ponta da garra (x, y, z em mm) e
    consegue o caminho inverso: dado um ponto, calcula os angulos com a garra apontando para
    BAIXO (pegar de cima). Arquivo kin.h.
  - MOVIMENTO EM XYZ: botoes para mover a ponta em X, Y e Z em linha reta (jog), usados para
    ENSINAR pontos: leve a garra ate o lugar e toque "Salvar ponto".
  - TAREFA "pegar e levar": escolha o ponto de pegar (A) e o de soltar (B). O braco abre a garra,
    vai por cima de A, desce reto, fecha, sobe, vai por cima de B, desce, solta e sobe.
    Arquivo tasks.h.
  - As poses por juntas da versao 1 sairam desta versao (os pontos ensinados as substituem).

  LIMITES IMPORTANTES
  -------------------
  - Servos de hobby nao informam a posicao real: o desenho e a posicao XYZ sao o que o braco
    DEVERIA estar fazendo. Se ele travar ou ceder com peso, nada percebe.
  - O giro do punho vem ANTES da inclinacao na montagem deste braco. Com a garra para baixo,
    o giro fica fixo no neutro e quem orienta os dedos e a base: os dedos sempre abrem
    perpendiculares a direcao do braco.
  - Ao ligar, o firmware ainda assume que o braco esta na pose "home" (ver versao 1).
  - Precisao esperada com MG996R: alguns mm ate ~1 cm.

  ARQUIVOS
  --------
  braco_esp32_ik.ino -> este: Wi-Fi, rotas HTTP, servos, calibracao, pontos, loop.
  motion.h           -> rampa de velocidade das juntas (igual a versao 1).
  kin.h              -> cinematica direta/inversa e mapeamento servo <-> junta (testado no PC).
  tasks.h            -> movimentos em linha reta e sequencia "pegar e levar" (testado no PC).
  pagina.h / .html   -> pagina de controle com as 3 vistas.

  LIGACAO E GRAVACAO: iguais a versao 1 (ver comentario no topo de braco_esp32.ino).
  Bibliotecas: pacote "esp32 by Espressif" + "Adafruit PWM Servo Driver Library".
*/
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include "motion.h"
#include "kin.h"
#include "tasks.h"
#include "pagina.h"

// ========================================================================================
// CONFIGURACAO
// ========================================================================================
const char* AP_SSID = "BracoESP32";
const char* AP_PASS = "braco1234";
#define SDA_PIN 21
#define SCL_PIN 22
#define OE_PIN   4
#define PCA_ADDR 0x40

// Juntas: nome, canal PCA9685, min, max (graus de SERVO), home, pulso 0 grau, pulso 180, graus/s.
// Na versao 2 os limites ficam abertos (0..180) para a calibracao conseguir alcancar as poses
// de referencia. Depois de calibrar, aperte-os se alguma junta bater em algo.
const JointCfg CFG[] = {
  {"Base",        0,   0, 180,  90, 500, 2500, 90},
  {"Ombro",       1,   0, 180,  90, 500, 2500, 60},
  {"Cotovelo",    2,   0, 180,  90, 500, 2500, 60},
  {"Punho",       3,   0, 180,  90, 500, 2500, 120},
  {"Giro punho",  4,   0, 180,  90, 500, 2500, 120},
  {"Garra",       5,   0, 180,  60, 500, 2500, 120},
};
const int NJ = 6;
enum { J_BASE = 0, J_OMBRO, J_COTOVELO, J_PUNHO, J_GIRO, J_GARRA };

ArmModel MODEL;                // medidas do braco (kin.h), tiradas do Fusion

// Caixa da base no sistema do robo (mm) - usada para nao deixar a garra descer em cima dela
const float BOX_X0 = -70, BOX_X1 = 84, BOX_Y = 56, BOX_H = 56, BOX_MARGEM = 15;
const int NPTS = 12;           // quantos pontos ensinados cabem na memoria
// ========================================================================================

Adafruit_PWMServoDriver pwm(PCA_ADDR, Wire);
WebServer server(80);
Preferences prefs;

Joint J[NJ];
bool engaged = false, pcaOk = false;
float speedPct = 40;
uint32_t lastTick = 0;
String lastErr = "";

// ---------------------------- calibracao ----------------------------
// Valores de servo registrados em cada passo do assistente. NAN = ainda nao registrado.
struct CalRaw {
  float vert[4];        // passo 1: braco todo em pe -> ombro, cotovelo, punho e giro (neutro)
  float baseFrente;     // passo 2: base apontando para a frente        (q0 = 0)
  float baseEsq;        // passo 3: base apontando para a esquerda      (q0 = +90)
  float ombroHoriz;     // passo 4: braco (ombro->cotovelo) na horizontal (q1 = 0)
  float cotov90;        // passo 5: antebraco dobrado 90 graus para a frente (q2 = -90)
  float punho90;        // passo 6: garra dobrada 90 graus para a frente (q3 = -90)
  float garraAberta;    // passo 7
  float garraFechada;   // passo 8
} calRaw;
JointCal cal[4];        // mapeamento calculado para base, ombro, cotovelo, punho
bool calOk[4] = {false, false, false, false};
float giroNeutro = 90, garraAberta = 60, garraFechada = 110;

void calCompute() {
  calOk[0] = !isnan(calRaw.baseFrente) && !isnan(calRaw.baseEsq) && cal[0].fromTwo(calRaw.baseFrente, 0, calRaw.baseEsq, 90);
  calOk[1] = !isnan(calRaw.vert[0]) && !isnan(calRaw.ombroHoriz) && cal[1].fromTwo(calRaw.vert[0], 90, calRaw.ombroHoriz, 0);
  calOk[2] = !isnan(calRaw.vert[1]) && !isnan(calRaw.cotov90) && cal[2].fromTwo(calRaw.vert[1], 0, calRaw.cotov90, -90);
  calOk[3] = !isnan(calRaw.vert[2]) && !isnan(calRaw.punho90) && cal[3].fromTwo(calRaw.vert[2], 0, calRaw.punho90, -90);
  // sem calibracao: palpite (servo 90 = pose em pe, sinal positivo) so para o desenho funcionar
  if (!calOk[0]) { cal[0].sA = 90; cal[0].qA = 0;  cal[0].k = 1; }
  if (!calOk[1]) { cal[1].sA = 90; cal[1].qA = 90; cal[1].k = 1; }
  if (!calOk[2]) { cal[2].sA = 90; cal[2].qA = 0;  cal[2].k = 1; }
  if (!calOk[3]) { cal[3].sA = 90; cal[3].qA = 0;  cal[3].k = 1; }
  if (!isnan(calRaw.vert[3])) giroNeutro = calRaw.vert[3];
  if (!isnan(calRaw.garraAberta)) garraAberta = calRaw.garraAberta;
  if (!isnan(calRaw.garraFechada)) garraFechada = calRaw.garraFechada;
}
bool calibrado() { return calOk[0] && calOk[1] && calOk[2] && calOk[3]; }
void calReset() {
  for (int i = 0; i < 4; i++) calRaw.vert[i] = NAN;
  calRaw.baseFrente = calRaw.baseEsq = calRaw.ombroHoriz = calRaw.cotov90 = calRaw.punho90 = NAN;
  calRaw.garraAberta = calRaw.garraFechada = NAN;
}
void calSave() { prefs.putBytes("cal", &calRaw, sizeof(calRaw)); }
void calLoad() {
  calReset();
  if (prefs.getBytesLength("cal") == sizeof(calRaw)) prefs.getBytes("cal", &calRaw, sizeof(calRaw));
  calCompute();
}

// ---------------------------- pontos ensinados ----------------------------
struct Ponto { char nome[16]; float x, y, z; bool usado; };
Ponto pts[NPTS];
void ptsSave() { prefs.putBytes("pts", pts, sizeof(pts)); }
void ptsLoad() {
  memset(pts, 0, sizeof(pts));
  if (prefs.getBytesLength("pts") == sizeof(pts)) prefs.getBytes("pts", pts, sizeof(pts));
}

// ---------------------------- saidas dos servos ----------------------------
void writeJoint(int i) { pwm.writeMicroseconds(CFG[i].ch, J[i].pulseUs()); }
void releaseJoint(int i) { J[i].on = false; pwm.setPWM(CFG[i].ch, 0, 4096); }
Sequencer seq;

void engageAll() {
  if (OE_PIN >= 0) digitalWrite(OE_PIN, LOW);
  for (int i = 0; i < NJ; i++) if (!J[i].on) { J[i].on = true; writeJoint(i); }
  engaged = true;
}
void stopAll() { seq.stop(); for (int i = 0; i < NJ; i++) J[i].tgt = J[i].cur; }
void relaxAll() { stopAll(); for (int i = 0; i < NJ; i++) releaseJoint(i); engaged = false; }

// ---------------------------- cinematica com o braco real ----------------------------
void qAtual(float q[4]) { for (int i = 0; i < 4; i++) q[i] = cal[i].toQ(J[i].cur); }

// Implementacao do ArmIface (tasks.h) usando os servos de verdade.
struct BracoReal : ArmIface {
  bool atTarget() override {
    for (int i = 0; i < NJ; i++) if (J[i].on && !J[i].atTarget(0.6f)) return false;
    return true;
  }
  Vec3 tcp() override { float q[4]; qAtual(q); return fk(MODEL, q); }
  bool moveTcp(const Vec3& p) override {
    if (!calibrado()) { lastErr = "calibre o braco antes de mover em XYZ"; return false; }
    if (p.z < 0) { lastErr = "ponto abaixo da mesa"; return false; }
    if (p.x > BOX_X0 - BOX_MARGEM && p.x < BOX_X1 + BOX_MARGEM && fabsf(p.y) < BOX_Y + BOX_MARGEM && p.z < BOX_H + BOX_MARGEM) {
      lastErr = "ponto em cima da caixa da base"; return false;
    }
    float q[4];
    if (!ikDown(MODEL, p, q)) { lastErr = "ponto fora do alcance do braco"; return false; }
    float s[4];
    for (int i = 0; i < 4; i++) {
      s[i] = cal[i].toS(q[i]);
      if (s[i] < CFG[i].minDeg || s[i] > CFG[i].maxDeg) {
        lastErr = String("limite do servo: ") + CFG[i].name + " precisaria de " + String(s[i], 0) + " graus";
        return false;
      }
    }
    if (!engaged) engageAll();
    for (int i = 0; i < 4; i++) J[i].setTarget(s[i]);
    J[J_GIRO].setTarget(giroNeutro);                       // com a garra para baixo, giro no neutro
    return true;
  }
  void setGrip(bool fechada) override { if (!engaged) engageAll(); J[J_GARRA].setTarget(fechada ? garraFechada : garraAberta); }
} braco;

float velMmS() { return speedPct * 1.2f; }                  // 100% = 120 mm/s

// Inicia uma sequencia ja montada em "seq"
void iniciaSeq() { lastErr = ""; if (!engaged) engageAll(); seq.start(braco, millis(), velMmS()); if (seq.error) lastErr = seq.error; }

// ========================================================================================
// API HTTP
//   /api/state, /api/model                         estado e medidas/calibracao (JSON)
//   /api/move?j0=..j5=   /api/speed?v=   /api/home   /api/engage   /api/relax   /api/stop
//   /api/jog?dx=&dy=&dz=  move a ponta em linha reta (mm, relativo)
//   /api/jogb?d=          gira a base d graus mantendo distancia e altura
//   /api/movel?x=&y=&z=   vai em linha reta ate um ponto absoluto
//   /api/grip?c=1|0       fecha / abre a garra
//   /api/pt/save?nome=    salva a posicao atual da ponta como ponto ensinado
//   /api/pt/del?i=   /api/pt/go?i=&h=   (go: vai por cima do ponto e desce reto)
//   /api/pick?a=&b=&h=    pegar no ponto a e levar ao ponto b (h = altura de aproximacao)
//   /api/cal/mark?p=1..8  registra o passo p da calibracao   /api/cal/reset
// ========================================================================================
void addF(String& s, const char* k, float v, int d = 1) { s += '"'; s += k; s += "\":"; s += isnan(v) ? String("null") : String(v, d); }

void sendState() {
  float q[4]; qAtual(q); float phi; Vec3 t = fk(MODEL, q, nullptr, &phi);
  String s; s.reserve(1600);
  s += "{\"pca\":"; s += pcaOk ? '1' : '0';
  s += ",\"engaged\":"; s += engaged ? '1' : '0';
  s += ",\"speed\":"; s += (int)speedPct;
  s += ",\"cal\":"; s += calibrado() ? '1' : '0';
  s += ",\"calOk\":["; for (int i = 0; i < 4; i++) { if (i) s += ','; s += calOk[i] ? '1' : '0'; } s += ']';
  s += ",\"tcp\":{"; addF(s, "x", t.x); s += ','; addF(s, "y", t.y); s += ','; addF(s, "z", t.z); s += ','; addF(s, "phi", phi); s += '}';
  s += ",\"q\":["; for (int i = 0; i < 4; i++) { if (i) s += ','; s += String(q[i], 1); } s += ']';
  s += ",\"seq\":{\"run\":"; s += seq.running ? '1' : '0'; s += ",\"i\":"; s += seq.cur; s += ",\"n\":"; s += seq.n; s += '}';
  s += ",\"err\":\""; s += lastErr; s += '"';
  s += ",\"j\":[";
  for (int i = 0; i < NJ; i++) {
    if (i) s += ',';
    s += "{\"n\":\""; s += CFG[i].name; s += "\",\"min\":"; s += (int)CFG[i].minDeg; s += ",\"max\":"; s += (int)CFG[i].maxDeg;
    s += ",\"a\":"; s += String(J[i].cur, 1); s += ",\"t\":"; s += String(J[i].tgt, 1); s += '}';
  }
  s += "],\"pts\":[";
  bool first = true;
  for (int i = 0; i < NPTS; i++) if (pts[i].usado) {
    if (!first) s += ',';
    first = false;
    s += "{\"i\":"; s += i; s += ",\"n\":\""; s += pts[i].nome; s += "\",";
    addF(s, "x", pts[i].x); s += ','; addF(s, "y", pts[i].y); s += ','; addF(s, "z", pts[i].z); s += '}';
  }
  s += "]}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json; charset=utf-8", s);
}

void sendModel() {
  String s; s.reserve(900);
  s += "{"; addF(s, "a", MODEL.a); s += ','; addF(s, "h1", MODEL.h1); s += ',';
  addF(s, "L1", MODEL.L1); s += ','; addF(s, "L2", MODEL.L2); s += ','; addF(s, "L3", MODEL.L3);
  s += ",\"box\":["; s += String(BOX_X0, 0); s += ','; s += String(BOX_X1, 0); s += ','; s += String(BOX_Y, 0); s += ','; s += String(BOX_H, 0); s += ']';
  s += ",\"cal\":[";
  for (int i = 0; i < 4; i++) { if (i) s += ','; s += '{'; addF(s, "sA", cal[i].sA, 2); s += ','; addF(s, "qA", cal[i].qA, 2); s += ','; addF(s, "k", cal[i].k, 4); s += ",\"ok\":"; s += calOk[i] ? '1' : '0'; s += '}'; }
  s += "],\"raw\":[";
  float r[] = {calRaw.vert[0], calRaw.baseFrente, calRaw.baseEsq, calRaw.ombroHoriz, calRaw.cotov90, calRaw.punho90, calRaw.garraAberta, calRaw.garraFechada};
  for (int i = 0; i < 8; i++) { if (i) s += ','; s += isnan(r[i]) ? String("null") : String(r[i], 1); }
  s += "]";
  s += ','; addF(s, "giro", giroNeutro); s += ','; addF(s, "gA", garraAberta); s += ','; addF(s, "gF", garraFechada);
  s += "}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json; charset=utf-8", s);
}

float argF(const char* k, float def = 0) { return server.hasArg(k) ? server.arg(k).toFloat() : def; }

void handleMove() {
  for (int i = 0; i < NJ; i++) {
    String k = "j" + String(i);
    if (server.hasArg(k)) { if (!engaged) engageAll(); seq.stop(); J[i].setTarget(server.arg(k).toFloat()); }
  }
  sendState();
}

// move em linha reta ate p (uma sequencia de 1 passo)
void linha(Vec3 p) { seq.clear(); seq.add({ST_LIN, p, false, 0}); iniciaSeq(); }

void setupRoutes() {
  server.on("/", HTTP_GET, []() { server.send_P(200, "text/html; charset=utf-8", PAGINA); });
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/model", HTTP_GET, sendModel);
  server.on("/api/move", HTTP_GET, handleMove);
  server.on("/api/speed", HTTP_GET, []() { float v = argF("v", 40); speedPct = v < 5 ? 5 : (v > 100 ? 100 : v); sendState(); });
  server.on("/api/home", HTTP_GET, []() { seq.stop(); if (!engaged) engageAll(); for (int i = 0; i < NJ; i++) J[i].setTarget(CFG[i].homeDeg); sendState(); });
  server.on("/api/engage", HTTP_GET, []() { engageAll(); sendState(); });
  server.on("/api/relax", HTTP_GET, []() { relaxAll(); sendState(); });
  server.on("/api/stop", HTTP_GET, []() { stopAll(); sendState(); });

  server.on("/api/jog", HTTP_GET, []() {
    Vec3 t = braco.tcp();
    linha(v3(t.x + argF("dx"), t.y + argF("dy"), t.z + argF("dz")));
    sendState();
  });
  server.on("/api/jogb", HTTP_GET, []() {      // gira a base mantendo raio e altura
    Vec3 t = braco.tcp(); float r = sqrtf(t.x * t.x + t.y * t.y), a = atan2f(t.y, t.x) + deg2rad(argF("d"));
    seq.clear(); seq.add({ST_JNT, v3(r * cosf(a), r * sinf(a), t.z), false, 0}); iniciaSeq();
    sendState();
  });
  server.on("/api/movel", HTTP_GET, []() { linha(v3(argF("x"), argF("y"), argF("z"))); sendState(); });
  server.on("/api/grip", HTTP_GET, []() { braco.setGrip(argF("c") > 0.5f); sendState(); });

  server.on("/api/pt/save", HTTP_GET, []() {
    int k = -1; for (int i = 0; i < NPTS; i++) if (!pts[i].usado) { k = i; break; }
    if (k < 0) lastErr = "memoria de pontos cheia";
    else if (!calibrado()) lastErr = "calibre antes de ensinar pontos";
    else {
      Vec3 t = braco.tcp();
      String nome = server.hasArg("nome") && server.arg("nome").length() ? server.arg("nome") : String("P") + String(k + 1);
      strncpy(pts[k].nome, nome.c_str(), 15); pts[k].nome[15] = 0;
      for (char* c = pts[k].nome; *c; c++) if (*c == '"' || *c == '\\') *c = '_';   // nao quebrar o JSON
      pts[k].x = t.x; pts[k].y = t.y; pts[k].z = t.z; pts[k].usado = true; ptsSave(); lastErr = "";
    }
    sendState();
  });
  server.on("/api/pt/del", HTTP_GET, []() { int k = (int)argF("i", -1); if (k >= 0 && k < NPTS) { pts[k].usado = false; ptsSave(); } sendState(); });
  server.on("/api/pt/go", HTTP_GET, []() {
    int k = (int)argF("i", -1); float h = argF("h", 40);
    if (k >= 0 && k < NPTS && pts[k].usado) {
      Vec3 p = v3(pts[k].x, pts[k].y, pts[k].z);
      seq.clear(); seq.add({ST_JNT, v3(p.x, p.y, p.z + h), false, 0}); seq.add({ST_LIN, p, false, 0}); iniciaSeq();
    }
    sendState();
  });
  server.on("/api/pick", HTTP_GET, []() {
    int a = (int)argF("a", -1), b = (int)argF("b", -1); float h = argF("h", 40);
    if (a < 0 || b < 0 || a >= NPTS || b >= NPTS || !pts[a].usado || !pts[b].usado) lastErr = "escolha os pontos A e B";
    else {
      buildPickPlace(seq, v3(pts[a].x, pts[a].y, pts[a].z), v3(pts[b].x, pts[b].y, pts[b].z), h, 500);
      iniciaSeq();
    }
    sendState();
  });

  server.on("/api/cal/mark", HTTP_GET, []() {
    int p = (int)argF("p", 0);
    switch (p) {
      case 1: for (int i = 0; i < 3; i++) calRaw.vert[i] = J[J_OMBRO + i].cur; calRaw.vert[3] = J[J_GIRO].cur; break;
      case 2: calRaw.baseFrente = J[J_BASE].cur; break;
      case 3: calRaw.baseEsq = J[J_BASE].cur; break;
      case 4: calRaw.ombroHoriz = J[J_OMBRO].cur; break;
      case 5: calRaw.cotov90 = J[J_COTOVELO].cur; break;
      case 6: calRaw.punho90 = J[J_PUNHO].cur; break;
      case 7: calRaw.garraAberta = J[J_GARRA].cur; break;
      case 8: calRaw.garraFechada = J[J_GARRA].cur; break;
    }
    calCompute(); calSave(); sendModel();
  });
  server.on("/api/cal/reset", HTTP_GET, []() { calReset(); calCompute(); calSave(); sendModel(); });
  server.onNotFound([]() { server.send(404, "text/plain", "nao encontrado"); });
}

// ========================================================================================
// SETUP / LOOP
// ========================================================================================
void setup() {
  Serial.begin(115200);
  if (OE_PIN >= 0) { pinMode(OE_PIN, OUTPUT); digitalWrite(OE_PIN, HIGH); }
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.beginTransmission(PCA_ADDR);
  pcaOk = (Wire.endTransmission() == 0);
  if (pcaOk) {
    pwm.begin(); Wire.setClock(400000); pwm.setOscillatorFrequency(27000000); pwm.setPWMFreq(50);
    for (int i = 0; i < 16; i++) pwm.setPWM(i, 0, 4096);
  } else Serial.println("PCA9685 NAO encontrado - confira SDA/SCL/alimentacao");

  for (int i = 0; i < NJ; i++) J[i].init(CFG[i]);
  prefs.begin("braco2", false);           // namespace separado da versao 1
  calLoad();
  ptsLoad();

  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  Serial.print("Wi-Fi: "); Serial.print(AP_SSID); Serial.print("  IP: "); Serial.println(WiFi.softAPIP());
  setupRoutes();
  server.begin();
  lastTick = millis();
}

void loop() {
  server.handleClient();
  uint32_t now = millis();
  if (now - lastTick >= 20) {                          // 50 Hz
    float dt = (now - lastTick) / 1000.0f; lastTick = now;
    seq.update(braco, now, dt, velMmS());              // novos alvos (linha reta / tarefa)
    if (seq.error && lastErr.length() == 0) lastErr = seq.error;
    // Em linha reta a velocidade ja vem do proprio caminho, entao as juntas podem ir no maximo.
    // Nos outros casos (sliders, deslocamentos JNT) vale a velocidade escolhida no app.
    bool emLinha = seq.running && seq.cur >= 0 && seq.steps[seq.cur].type == ST_LIN;
    float scale = emLinha ? 1.0f : speedPct / 100.0f;
    for (int i = 0; i < NJ; i++) if (J[i].step(dt, scale) && pcaOk) writeJoint(i);
  }
}
```

### kin.h
`braco_esp32_ik/kin.h`

```cpp
/*
  kin.h - cinematica do braco (direta e inversa) + calibracao. SEM dependencia do Arduino.

  SISTEMA DE COORDENADAS DO ROBO (mm)
    origem: no eixo de giro da base, na altura da MESA (fundo da caixa)
    x: para a frente (lado da garra / logo UFMT)     y: para a esquerda     z: para cima

  ANGULOS DAS JUNTAS (graus, "q")
    q0: giro da base. 0 = braco apontando para a frente, positivo = gira para a esquerda.
    q1: ombro. Angulo do braco (ombro->cotovelo) medido da horizontal. 90 = braco em pe.
    q2: cotovelo, RELATIVO ao braco. 0 = antebraco alinhado com o braco. Negativo = dobra
        para a frente/baixo.
    q3: punho (inclinacao), RELATIVO ao antebraco. 0 = garra alinhada com o antebraco.
    Direcao absoluta da garra no plano do braco: phi = q1 + q2 + q3.
    Garra apontando para baixo (pegar de cima): phi = -90.

  MEDIDAS (tiradas do modelo do Fusion, entre os eixos dos servos)
    ombro: 13,8 mm a frente do eixo da base e 97,5 mm acima da mesa
    L1 (ombro -> cotovelo) 120,0   L2 (cotovelo -> eixo do punho) 119,7
    L3 (eixo do punho -> centro entre as pontas dos dedos) 119,2

  CALIBRACAO (servo <-> junta)
    Cada servo recebe um angulo de comando "s" (0..180). A junta real gira q:
        q = qA + k * (s - sA)
    (sA, qA) e o ponto A da calibracao e k (graus de junta por grau de servo, com sinal)
    vem do ponto B: k = (qB - qA) / (sB - sA). Sem calibrar, usa k = 1 e sA = 90.
*/
#pragma once
#include <math.h>

struct ArmModel {
  float a = 13.8f, h1 = 97.5f;          // posicao do eixo do ombro (frente, altura)
  float L1 = 120.0f, L2 = 119.7f, L3 = 119.2f;
};

struct JointCal {                        // mapeamento servo <-> junta de UMA junta
  float sA = 90, qA = 0, k = 1;
  float toQ(float s) const { return qA + k * (s - sA); }
  float toS(float q) const { return sA + (q - qA) / k; }
  // define a partir de dois pontos medidos (retorna false se os pontos forem iguais)
  bool fromTwo(float s1, float q1, float s2, float q2) {
    if (fabsf(s2 - s1) < 3.0f) return false;          // precisa de pelo menos 3 graus de diferenca
    sA = s1; qA = q1; k = (q2 - q1) / (s2 - s1);
    return true;
  }
};

struct Vec3 { float x = 0, y = 0, z = 0; };

static inline float deg2rad(float d) { return d * 0.01745329252f; }
static inline float rad2deg(float r) { return r * 57.2957795131f; }

// Cinematica direta: angulos q[0..3] -> posicao da ponta (TCP) e dos pontos do esqueleto.
// pts (opcional, 5 pontos): base no ombro, ombro, cotovelo, punho, ponta.
inline Vec3 fk(const ArmModel& m, const float q[4], Vec3* pts = nullptr, float* phiOut = nullptr) {
  float c0 = cosf(deg2rad(q[0])), s0 = sinf(deg2rad(q[0]));
  float a1 = deg2rad(q[1]), a2 = deg2rad(q[1] + q[2]), a3 = deg2rad(q[1] + q[2] + q[3]);
  // no plano do braco: r = distancia horizontal ao eixo da base, z = altura
  float rS = m.a, zS = m.h1;
  float rE = rS + m.L1 * cosf(a1), zE = zS + m.L1 * sinf(a1);
  float rP = rE + m.L2 * cosf(a2), zP = zE + m.L2 * sinf(a2);
  float rT = rP + m.L3 * cosf(a3), zT = zP + m.L3 * sinf(a3);
  auto P = [&](float r, float z) { Vec3 v; v.x = r * c0; v.y = r * s0; v.z = z; return v; };
  if (pts) { pts[0] = P(0, zS); pts[1] = P(rS, zS); pts[2] = P(rE, zE); pts[3] = P(rP, zP); pts[4] = P(rT, zT); }
  if (phiOut) *phiOut = q[1] + q[2] + q[3];
  return P(rT, zT);
}

// Cinematica inversa com a garra apontando para baixo (phi = -90), solucao "cotovelo para cima".
// Retorna false se o ponto estiver fora do alcance.
inline bool ikDown(const ArmModel& m, Vec3 t, float q[4]) {
  float r = sqrtf(t.x * t.x + t.y * t.y);
  if (r < 1.0f) return false;                           // em cima do eixo da base: indefinido
  q[0] = rad2deg(atan2f(t.y, t.x));
  float wr = r, wz = t.z + m.L3;                        // punho fica L3 acima da ponta
  float dx = wr - m.a, dz = wz - m.h1;
  float D = (dx * dx + dz * dz - m.L1 * m.L1 - m.L2 * m.L2) / (2 * m.L1 * m.L2);
  if (D > 1.0f || D < -1.0f) return false;              // longe ou perto demais
  float a2 = -acosf(D);                                 // cotovelo para cima (antebraco dobra para baixo)
  float a1 = atan2f(dz, dx) - atan2f(m.L2 * sinf(a2), m.L1 + m.L2 * cosf(a2));
  q[1] = rad2deg(a1);
  q[2] = rad2deg(a2);
  q[3] = -90.0f - q[1] - q[2];
  return true;
}
```

### tasks.h
`braco_esp32_ik/tasks.h`

```cpp
/*
  tasks.h - movimentos no espaco (XYZ) e a tarefa "pegar e levar". SEM dependencia do Arduino.

  Aqui ficam:
  - ArmIface: o que o sequenciador precisa do braco (implementado no .ino e no teste do PC).
  - Sequencer: executa uma lista de passos, um de cada vez:
        LIN   - vai em LINHA RETA ate um ponto, mantendo a garra para baixo
                (o ponto e recalculado pela cinematica inversa a cada 20 ms)
        JNT   - vai ate um ponto pelo caminho mais curto das juntas (usado nos deslocamentos
                longos, mais seguro que linha reta entre pontos distantes)
        GRIP  - abre ou fecha a garra e espera o tempo indicado
        WAIT  - so espera
  - buildPickPlace(): monta a sequencia "pegar em A e levar para B".
*/
#pragma once
#include <stdint.h>
#include <math.h>
#include "kin.h"

struct ArmIface {
  virtual bool atTarget() = 0;                 // todas as juntas chegaram ao alvo?
  virtual Vec3 tcp() = 0;                      // posicao atual da ponta (cinematica direta)
  virtual bool moveTcp(const Vec3& p) = 0;     // IK + novos alvos das juntas (false = fora do alcance)
  virtual void setGrip(bool closed) = 0;       // garra fechada/aberta
  virtual ~ArmIface() {}
};

enum StepType : uint8_t { ST_LIN, ST_JNT, ST_GRIP, ST_WAIT };
struct Step { StepType type; Vec3 p; bool closed; uint32_t ms; };

static inline Vec3 v3(float x, float y, float z) { Vec3 v; v.x = x; v.y = y; v.z = z; return v; }
static inline float dist3(const Vec3& a, const Vec3& b) {
  float dx = a.x - b.x, dy = a.y - b.y, dz = a.z - b.z; return sqrtf(dx * dx + dy * dy + dz * dz);
}

struct Sequencer {
  static const int MAXS = 16;
  Step steps[MAXS];
  int n = 0, cur = -1;
  bool running = false;
  const char* error = nullptr;                 // motivo da parada, se houve erro
  // estado do passo atual
  Vec3 p0, p1; float T = 0, t = 0; uint32_t waitUntil = 0; bool phaseDone = false;

  void clear() { n = 0; cur = -1; running = false; error = nullptr; }
  bool add(const Step& s) { if (n >= MAXS) return false; steps[n++] = s; return true; }
  void start(ArmIface& arm, uint32_t now, float speedMmS) {
    if (n == 0) return;
    running = true; error = nullptr; cur = 0;
    beginStep(arm, now, speedMmS);
  }
  void stop() { running = false; cur = -1; }

  // velocidade em mm/s para os passos LIN
  void update(ArmIface& arm, uint32_t now, float dt, float speedMmS) {
    if (!running) return;
    Step& s = steps[cur];
    switch (s.type) {
      case ST_LIN: {
        if (t < T) {
          t += dt; float u = t >= T ? 1.0f : t / T;
          u = u * u * (3 - 2 * u);             // acelera e desacelera suave (smoothstep)
          Vec3 p = v3(p0.x + (p1.x - p0.x) * u, p0.y + (p1.y - p0.y) * u, p0.z + (p1.z - p0.z) * u);
          if (!arm.moveTcp(p)) { fail("ponto fora do alcance no caminho"); return; }
        } else if (arm.atTarget()) advance(&arm, now, speedMmS);
        break;
      }
      case ST_JNT:
        if (arm.atTarget()) advance(&arm, now, speedMmS);
        break;
      case ST_GRIP:
      case ST_WAIT:
        if ((int32_t)(now - waitUntil) >= 0 && arm.atTarget()) advance(&arm, now, speedMmS);
        break;
    }
  }

  void fail(const char* why) { error = why; running = false; }

  // inicia o proximo passo (ou termina)
  void advance(ArmIface* arm, uint32_t now, float speedMmS) {
    cur++;
    if (cur >= n) { running = false; cur = -1; return; }
    beginStep(*arm, now, speedMmS);
  }

  void beginStep(ArmIface& arm, uint32_t now, float speedMmS) {
    Step& s = steps[cur];
    if (s.type == ST_LIN) {
      p0 = arm.tcp(); p1 = s.p; t = 0;
      T = dist3(p0, p1) / (speedMmS < 5 ? 5 : speedMmS);
      if (T < 0.05f) T = 0.05f;
    } else if (s.type == ST_JNT) {
      if (!arm.moveTcp(s.p)) fail("ponto fora do alcance");
    } else if (s.type == ST_GRIP) {
      arm.setGrip(s.closed); waitUntil = now + s.ms;
    } else {
      waitUntil = now + s.ms;
    }
  }
};

// Monta "pegar em A e levar para B". h = altura de aproximacao acima dos pontos (mm).
inline void buildPickPlace(Sequencer& sq, Vec3 A, Vec3 B, float h, uint32_t gripMs) {
  sq.clear();
  Vec3 Au = v3(A.x, A.y, A.z + h), Bu = v3(B.x, B.y, B.z + h);
  sq.add({ST_GRIP, Vec3(), false, gripMs});   // 1. abre a garra
  sq.add({ST_JNT, Au, false, 0});             // 2. vai para cima do objeto
  sq.add({ST_LIN, A, false, 0});              // 3. desce reto
  sq.add({ST_GRIP, Vec3(), true, gripMs});    // 4. fecha a garra
  sq.add({ST_LIN, Au, false, 0});             // 5. sobe reto
  sq.add({ST_JNT, Bu, false, 0});             // 6. vai para cima do destino
  sq.add({ST_LIN, B, false, 0});              // 7. desce reto
  sq.add({ST_GRIP, Vec3(), false, gripMs});   // 8. solta
  sq.add({ST_LIN, Bu, false, 0});             // 9. sobe reto
}
```

### motion.h
`braco_esp32_ik/motion.h`

```cpp
/*
  motion.h - logica de movimento do braco, SEM dependencia do Arduino.

  O QUE TEM AQUI
  - JointCfg : configuracao fixa de cada junta (limites, home, pulsos, velocidade).
  - Joint    : estado de uma junta. A cada passo de 20 ms, step() aproxima o angulo atual
               do alvo sem passar da velocidade maxima -> movimento suave, sem trancos.
               pulseUs() converte o angulo (0..180) no pulso do servo em microssegundos.
  - Player   : executa as poses salvas em ordem. So avanca para a proxima pose quando
               todos os servos chegaram ao alvo e a pausa (dwell) terminou. Pode repetir.

  Por nao usar nada do Arduino, este arquivo foi compilado e testado no PC (g++), com
  testes da rampa de velocidade, dos limites, da conversao de pulso e da sequencia.
*/
#pragma once
#include <math.h>
#include <stdint.h>

struct JointCfg {
  const char* name;   // nome mostrado no app
  uint8_t ch;         // canal no PCA9685 (0..15)
  float minDeg;       // limite mecanico minimo (graus)
  float maxDeg;       // limite mecanico maximo (graus)
  float homeDeg;      // posicao de repouso
  uint16_t usMin;     // pulso em 0 grau (microssegundos)
  uint16_t usMax;     // pulso em 180 graus
  float maxDps;       // velocidade maxima (graus/s) a 100%
};

struct Joint {
  JointCfg cfg;
  float cur = 0, tgt = 0;
  bool on = false;    // false = canal desligado (servo "solto")

  void init(const JointCfg& c) { cfg = c; cur = tgt = c.homeDeg; on = false; }

  float clampDeg(float a) const {
    if (a < cfg.minDeg) return cfg.minDeg;
    if (a > cfg.maxDeg) return cfg.maxDeg;
    return a;
  }
  void setTarget(float a) { tgt = clampDeg(a); }

  // Avanca um passo de dt segundos. speedScale: 0.05..1.0. Retorna true se mexeu.
  bool step(float dt, float speedScale) {
    if (!on) return false;
    float maxStep = cfg.maxDps * speedScale * dt;
    float d = tgt - cur;
    if (fabsf(d) < 1e-4f) return false;
    if (fabsf(d) <= maxStep) cur = tgt;
    else cur += (d > 0 ? maxStep : -maxStep);
    return true;
  }

  uint16_t pulseUs() const {
    float a = cur < 0 ? 0 : (cur > 180 ? 180 : cur);
    return (uint16_t)(cfg.usMin + (a / 180.0f) * (float)(cfg.usMax - cfg.usMin) + 0.5f);
  }
  bool atTarget(float tol = 0.4f) const { return fabsf(tgt - cur) <= tol; }
};

// Proximo slot usado a partir de 'from' (circular). Retorna -1 se nao houver nenhum.
inline int nextUsedSlot(const bool* used, int n, int from) {
  for (int k = 0; k < n; k++) {
    int i = (from + k) % n;
    if (used[i]) return i;
  }
  return -1;
}

// Sequenciador de poses: vai de pose em pose, esperando chegar + pausa.
struct Player {
  bool playing = false, loop = false, waiting = false;
  int idx = -1;                 // pose atual
  uint32_t dwellMs = 600;
  uint32_t waitUntil = 0;

  // Chame em cada ciclo. Devolve o indice da pose para a qual se deve ir agora (ou -1).
  // allAtTarget: todos os servos chegaram ao alvo. used[]: slots salvos.
  int update(uint32_t nowMs, bool allAtTarget, const bool* used, int n) {
    if (!playing) return -1;
    if (idx < 0) {                       // inicio
      int i = nextUsedSlot(used, n, 0);
      if (i < 0) { playing = false; return -1; }
      idx = i; waiting = false;
      return idx;
    }
    if (!waiting) {
      if (allAtTarget) { waiting = true; waitUntil = nowMs + dwellMs; }
      return -1;
    }
    if ((int32_t)(nowMs - waitUntil) < 0) return -1;
    // proxima pose
    int nxt = nextUsedSlot(used, n, (idx + 1) % n);
    bool wrapped = (nxt <= idx);
    if (nxt < 0 || (wrapped && !loop)) { playing = false; idx = -1; waiting = false; return -1; }
    idx = nxt; waiting = false;
    return idx;
  }
  void start(bool lp, uint32_t dwell) { playing = true; loop = lp; dwellMs = dwell; idx = -1; waiting = false; }
  void stop() { playing = false; idx = -1; waiting = false; }
};
```

### pagina.html
`braco_esp32_ik/pagina.html`

```html
<!doctype html>
<!--
  Pagina de controle - versao 2 (servida pelo ESP32 em http://192.168.4.1)

  O QUE ELA FAZ
  - Desenha o braco em 3 vistas: 3/4 (grande), lado e cima. O desenho cheio e onde o braco
    esta; o tracejado e para onde ele vai (acompanha o slider enquanto voce arrasta).
    A conta (cinematica direta) e feita aqui mesmo no navegador com as medidas e a
    calibracao que o ESP32 envia em /api/model.
  - Aba JUNTAS: um slider por servo (igual a versao 1).
  - Aba MOVER XYZ: move a ponta da garra em linha reta (frente/tras, esquerda/direita,
    sobe/desce), gira a base, abre/fecha a garra e ENSINA pontos ("Salvar ponto aqui").
  - Aba TAREFA: escolhe o ponto onde pegar (A) e onde soltar (B) e executa.
  - Aba CALIBRACAO: assistente em 8 passos; cada passo mostra os sliders que voce precisa.
  - Fila de envio dos sliders igual a versao 1 (um pedido por vez, so o valor mais novo).
  - Nao usa nada da internet.
-->
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark"><meta name="theme-color" content="#0D2648">
<title>Braço ESP32</title>
<style>
:root{--bg:#0D2648;--card:#0D2A4F;--view:#0A1F3D;--ink:#FFFFFF;--dim:#E3E5E8;--mute:#88A5D6;--line:rgba(136,165,214,.22);--acc:#038FFD;--accink:#FFFFFF;--deep:#053A96;--ok:#4ADE80;--bad:#F0525E;--track:rgba(136,165,214,.28);--arm:#38A8FF;--ghost:rgba(136,165,214,.75);--grid:rgba(136,165,214,.13);--box:#88A5D6;--pt:#4ADE80;--mono:ui-monospace,'IBM Plex Mono',SFMono-Regular,Consolas,monospace}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.4 "Space Grotesk",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;padding:max(14px,env(safe-area-inset-top)) 14px 40px}
main{max-width:600px;margin:0 auto;display:grid;gap:12px}
header{display:flex;align-items:center;justify-content:space-between;gap:12px}
h1{font-size:20px;margin:0;font-weight:650}
.st{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--mute)}
.dot{width:10px;height:10px;border-radius:50%;background:var(--bad)}.dot.on{background:var(--ok)}
.card{background:var(--card);border:1px solid var(--line);border-radius:3px;padding:12px}
.row{display:flex;gap:8px;flex-wrap:wrap}.row>button{flex:1}
button{font:inherit;font-weight:600;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:3px;padding:8px 12px;min-height:42px;cursor:pointer}
button:active{transform:translateY(1px)}button:disabled{opacity:.4}
button.pri{background:var(--acc);border-color:var(--acc);color:var(--accink)}
button.stop{background:var(--bad);border-color:var(--bad);color:#fff;flex:1}
button.sm{min-height:34px;padding:4px 10px;font-size:14px}
.views{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.views canvas{width:100%;display:block;border-radius:3px;background:var(--view);border:1px solid var(--line)}
.views .big{grid-column:1/3}
.vl{font-size:12px;color:var(--mute);margin:2px 0 0 4px}
.tcp{display:flex;justify-content:space-between;font-variant-numeric:tabular-nums;font-size:14px;color:var(--mute);margin-top:8px;flex-wrap:wrap;gap:4px}
.warn{color:var(--bad);font-size:13px;margin-top:6px}
.tabs{display:flex;gap:4px;background:var(--card);border:1px solid var(--line);border-radius:3px;padding:4px}
.tabs button{flex:1;border:0;min-height:38px;font-size:14px;padding:4px}
.tabs button.on{background:var(--acc);color:var(--accink)}
.tab{display:none}.tab.on{display:grid;gap:12px}
.j{display:grid;gap:4px;padding:8px 0;border-top:1px solid var(--line)}.j:first-child{border-top:0;padding-top:0}
.jh{display:flex;justify-content:space-between}.jn{font-weight:600}.jv{color:var(--mute);font-variant-numeric:tabular-nums}
.jc{display:grid;grid-template-columns:40px 1fr 40px;gap:8px;align-items:center}
.jc button{padding:0;min-height:38px;font-size:20px}
input[type=range]{width:100%;height:38px;background:transparent;-webkit-appearance:none;appearance:none;touch-action:pan-y}
input[type=range]::-webkit-slider-runnable-track{height:6px;border-radius:3px;background:var(--track)}
input[type=range]::-moz-range-track{height:6px;border-radius:3px;background:var(--track)}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:26px;height:26px;border-radius:50%;background:var(--acc);margin-top:-10px;border:3px solid var(--card);box-shadow:0 0 0 1px var(--acc)}
input[type=range]::-moz-range-thumb{width:20px;height:20px;border-radius:50%;background:var(--acc);border:3px solid var(--card)}
h2{font-size:13px;margin:0 0 8px;text-transform:uppercase;letter-spacing:.06em;color:var(--mute);font-weight:650}
.jog{display:grid;grid-template-columns:repeat(3,1fr) 12px 1fr;gap:6px}
.jog button{min-height:52px;font-size:14px}
.steps{display:flex;gap:6px;align-items:center;flex-wrap:wrap;font-size:14px;color:var(--mute)}
.steps button.on{background:var(--acc);color:var(--accink);border-color:var(--acc)}
.pts{display:grid;gap:6px}
.pt{display:flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:3px;padding:6px 8px;font-size:14px}
.pt b{min-width:56px}.pt span{flex:1;color:var(--mute);font-variant-numeric:tabular-nums}
input[type=text],input[type=number],select{font:inherit;padding:8px;border-radius:3px;border:1px solid var(--line);background:var(--bg);color:var(--ink);min-height:40px}
label.f{display:grid;gap:4px;font-size:14px;color:var(--mute)}
.cal{border:1px solid var(--line);border-radius:3px;padding:10px;display:grid;gap:6px}
.cal.cur{border-color:var(--acc)}
.cal .t{display:flex;justify-content:space-between;gap:8px;font-weight:600}
.cal .ok{color:var(--ok);font-weight:600;font-size:14px}.cal .no{color:var(--mute);font-size:14px}
.cal p{margin:0;font-size:14px;color:var(--mute)}
.msg{min-height:20px;font-size:13px;color:var(--mute)}
.prog{font-size:14px}
/* tema SETA */
h1{letter-spacing:-.01em}
.brand{font:500 11px/1 var(--mono);color:var(--acc);letter-spacing:.12em;text-transform:uppercase;margin-bottom:4px}
h2,.vl,.st,.jv,.tcp,.steps,.msg{font-family:var(--mono)}
h2{color:var(--acc);letter-spacing:.1em;font-size:12px}
button{background:transparent}
button:hover{border-color:var(--acc)}
button.pri:hover{background:var(--deep)}
.card{background:var(--card)}
.tabs button.on,.steps button.on{box-shadow:0 0 0 1px var(--acc)}
input[type=text],input[type=number],select{background:var(--view)}
</style>
</head>
<body>
<main>
<header><div><div class="brand">SETA · UFMT</div><h1>Braço ESP32</h1></div><div class="st"><span id="dot" class="dot"></span><span id="stt">conectando…</span></div></header>
<div class="row"><button class="stop" id="bStop">PARAR</button></div>

<!-- ===== vistas do braco ===== -->
<section class="card">
  <div class="views">
    <div class="big"><canvas id="v34" width="600" height="340"></canvas><div class="vl">3/4</div></div>
    <div><canvas id="vSide" width="300" height="240"></canvas><div class="vl">Lado</div></div>
    <div><canvas id="vTop" width="300" height="240"></canvas><div class="vl">Cima</div></div>
  </div>
  <div class="tcp"><span id="tcp">ponta: —</span><span id="phi"></span></div>
  <div class="warn" id="wcal"></div>
  <div class="warn" id="werr"></div>
</section>

<nav class="tabs" id="tabs">
  <button data-t="tJ" class="on">Juntas</button><button data-t="tX">Mover XYZ</button><button data-t="tT">Tarefa</button><button data-t="tC">Calibração</button>
</nav>

<!-- ===== aba juntas ===== -->
<div class="tab on" id="tJ">
  <section class="card">
    <div class="row" style="margin-bottom:10px"><button id="bEng" class="pri">Ligar servos</button><button id="bRelax">Soltar</button><button id="bHome">Home</button></div>
    <div id="joints"></div>
  </section>
  <section class="card"><h2>Velocidade</h2>
    <div class="jc" style="grid-template-columns:auto 1fr auto"><span>Lento</span><input type="range" id="speed" min="5" max="100" value="40"><span id="spv">40%</span></div>
  </section>
</div>

<!-- ===== aba mover XYZ / ensinar ===== -->
<div class="tab" id="tX">
  <section class="card">
    <h2>Mover a ponta (garra sempre para baixo)</h2>
    <div class="steps" style="margin-bottom:8px">Passo: <button class="sm" data-s="1">1</button><button class="sm on" data-s="5">5</button><button class="sm" data-s="10">10</button><button class="sm" data-s="20">20</button> mm</div>
    <div class="jog">
      <button data-j="rb+">⟲ base</button><button data-j="x+">Frente</button><button data-j="rb-">base ⟳</button><span></span><button data-j="z+">Subir</button>
      <button data-j="y+">Esquerda</button><button data-j="g">Garra</button><button data-j="y-">Direita</button><span></span><span></span>
      <span></span><button data-j="x-">Trás</button><span></span><span></span><button data-j="z-">Descer</button>
    </div>
  </section>
  <section class="card">
    <h2>Ensinar pontos</h2>
    <div class="row"><input type="text" id="ptName" placeholder="nome (ex.: pegar)" maxlength="15" style="flex:2"><button class="pri" id="bPt">Salvar ponto aqui</button></div>
    <div class="pts" id="pts" style="margin-top:10px"></div>
  </section>
</div>

<!-- ===== aba tarefa ===== -->
<div class="tab" id="tT">
  <section class="card">
    <h2>Pegar e levar</h2>
    <div style="display:grid;gap:10px;grid-template-columns:1fr 1fr">
      <label class="f">Pegar em (A)<select id="selA"></select></label>
      <label class="f">Soltar em (B)<select id="selB"></select></label>
      <label class="f">Altura de aproximação (mm)<input type="number" id="hAp" value="40" min="10" max="120" step="5"></label>
    </div>
    <div class="row" style="margin-top:10px"><button class="pri" id="bPick">▶ Executar</button><button id="bPStop">■ Parar</button></div>
    <div class="prog" id="prog" style="margin-top:8px"></div>
  </section>
</div>

<!-- ===== aba calibracao ===== -->
<div class="tab" id="tC">
  <section class="card">
    <h2>Calibração (faça uma vez, em ordem)</h2>
    <p style="margin:0 0 10px;font-size:14px;color:var(--mute)">Em cada passo, ajuste os sliders até o braço ficar na pose descrita (use um esquadro ou o nível do celular) e toque em <b>Registrar</b>. A calibração fica salva no ESP32.</p>
    <div id="calList" style="display:grid;gap:8px"></div>
    <div class="row" style="margin-top:10px"><button id="bCalReset">Apagar calibração</button></div>
  </section>
</div>
<div class="msg" id="msg"></div>
</main>

<script>
// ===================== estado e comunicacao =====================
const $=id=>document.getElementById(id);
let S=null,M=null,busy=false,queue={},lastOk=0,drag=-1,jogStep=5,task=null;
const sliders={};            // junta -> lista de sliders (a mesma junta pode aparecer em 2 abas)
function msg(t){$('msg').textContent=t;clearTimeout(msg.t);msg.t=setTimeout(()=>$('msg').textContent='',4000)}
async function api(p){const r=await fetch('/api/'+p,{cache:'no-store'});if(!r.ok)throw new Error(r.status);lastOk=Date.now();return r.json()}
async function act(p,ok){try{const d=await api(p);if(d.j)S=d;else M=d;render();if(ok)msg(ok)}catch(e){status(false)}}

// fila de envio dos sliders: um pedido por vez, so o valor mais novo de cada junta
async function pump(){
  if(busy)return;busy=true;
  try{while(Object.keys(queue).length){const q=queue;queue={};
    S=await api('move?'+Object.entries(q).map(([i,a])=>`j${i}=${a}`).join('&'));render();
    await new Promise(r=>setTimeout(r,30));}}catch(e){status(false)}
  busy=false;
}

// ===================== sliders =====================
function sliderRow(i){
  const j=S.j[i],d=document.createElement('div');d.className='j';
  d.innerHTML=`<div class="jh"><span class="jn">${j.n}</span><span class="jv">${Math.round(j.t)}°</span></div>
  <div class="jc"><button data-d="-1">−</button><input type="range" min="${j.min}" max="${j.max}" step="1" value="${j.t}"><button data-d="1">+</button></div>`;
  const s=d.querySelector('input'),v=d.querySelector('.jv');
  (sliders[i]=sliders[i]||[]).push({s,v});
  const set=val=>{sliders[i].forEach(o=>{o.s.value=val;o.v.textContent=val+'°'});queue[i]=val;pump();draw()};
  s.addEventListener('input',()=>{drag=i;set(s.value)});
  const end=()=>setTimeout(()=>{if(drag===i)drag=-1},400);
  s.addEventListener('change',end);s.addEventListener('pointerup',end);
  d.querySelectorAll('button').forEach(b=>b.onclick=()=>set(Math.max(+s.min,Math.min(+s.max,+s.value+(+b.dataset.d)))));
  return d;
}
function buildJoints(){const b=$('joints');b.innerHTML='';for(const k in sliders)delete sliders[k];S.j.forEach((_,i)=>b.appendChild(sliderRow(i)));buildCal()}

// ===================== cinematica direta (igual a kin.h) =====================
const rad=d=>d*Math.PI/180;
function toQ(i,s){const c=M.cal[i];return c.qA+c.k*(s-c.sA)}
function fk(s){ // s = angulos de servo [base, ombro, cotovelo, punho] -> pontos do esqueleto
  const q=[0,1,2,3].map(i=>toQ(i,s[i]));
  const c0=Math.cos(rad(q[0])),s0=Math.sin(rad(q[0]));
  const a1=rad(q[1]),a2=rad(q[1]+q[2]),a3=rad(q[1]+q[2]+q[3]);
  const rS=M.a,zS=M.h1,rE=rS+M.L1*Math.cos(a1),zE=zS+M.L1*Math.sin(a1);
  const rP=rE+M.L2*Math.cos(a2),zP=zE+M.L2*Math.sin(a2),rT=rP+M.L3*Math.cos(a3),zT=zP+M.L3*Math.sin(a3);
  const P=(r,z)=>[r*c0,r*s0,z];
  return {pts:[[0,0,M.box[3]],P(0,zS),P(rS,zS),P(rE,zE),P(rP,zP),P(rT,zT)],perp:[-s0,c0,0],q,phi:q[1]+q[2]+q[3]};
}

// ===================== desenho das 3 vistas =====================
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const VIEWS={
  v34:{az:rad(-55),el:rad(24),box:[-80,290,-240,240,0,360]},
  vSide:{proj:p=>[p[0],p[2]],box:[-90,330,0,380]},
  vTop:{proj:p=>[-p[1],p[0]],box:[-300,300,-90,330]},
};
(function(){const v=VIEWS.v34,ca=Math.cos(v.az),sa=Math.sin(v.az),ce=Math.cos(v.el),se=Math.sin(v.el);
  // camera ortografica: direita = (-sin az, cos az, 0); cima = (-cos az sin el, -sin az sin el, cos el)
  v.proj=p=>[-sa*p[0]+ca*p[1],-ca*se*p[0]-sa*se*p[1]+ce*p[2]];
  const b=v.box,xs=[],ys=[];for(const x of[b[0],b[1]])for(const y of[b[2],b[3]])for(const z of[b[4],b[5]]){const q=v.proj([x,y,z]);xs.push(q[0]);ys.push(q[1])}
  v.fit=[Math.min(...xs),Math.max(...xs),Math.min(...ys),Math.max(...ys)];
  VIEWS.vSide.fit=VIEWS.vSide.box;VIEWS.vTop.fit=VIEWS.vTop.box})();

function drawView(id,cur,ghost,openFrac){
  const cv=$(id),v=VIEWS[id],dpr=window.devicePixelRatio||1;
  const w=cv.clientWidth||cv.width,h=w*cv.height/cv.width;
  if(cv._w!==w){cv._w=w;cv.width=w*dpr;cv.height=h*dpr}
  const g=cv.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,w,h);
  const[f0,f1,f2,f3]=v.fit,sc=Math.min((w-16)/(f1-f0),(h-16)/(f3-f2)),ox=(w-(f1-f0)*sc)/2,oy=(h-(f3-f2)*sc)/2;
  const T=p=>{const q=v.proj(p);return[ox+(q[0]-f0)*sc,h-oy-(q[1]-f2)*sc]};
  const line=(a,b,col,wd,dash)=>{const A=T(a),B=T(b);g.strokeStyle=col;g.lineWidth=wd;g.setLineDash(dash||[]);g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(B[0],B[1]);g.stroke()};
  // mesa (grade de 50 mm) e alcance maximo
  const gc=css('--grid');
  for(let x=-100;x<=350;x+=50)line([x,-350,0],[x,350,0],gc,1);
  for(let y=-350;y<=350;y+=50)line([-100,y,0],[350,y,0],gc,1);
  const R=M.a+M.L1+M.L2;g.setLineDash([4,4]);g.strokeStyle=gc;g.lineWidth=1.5;g.beginPath();
  for(let a=-90;a<=90;a+=5){const p=T([R*Math.cos(rad(a)),R*Math.sin(rad(a)),0]);a===-90?g.moveTo(...p):g.lineTo(...p)}g.stroke();g.setLineDash([]);
  // caixa da base
  const[x0,x1,yb,zb]=M.box,bc=css('--box'),C=[[x0,-yb],[x1,-yb],[x1,yb],[x0,yb]];
  for(let i=0;i<4;i++){const a=C[i],b=C[(i+1)%4];line([...a,0],[...b,0],bc,1.2);line([...a,zb],[...b,zb],bc,1.2);line([...a,0],[...a,zb],bc,1.2)}
  // pontos ensinados
  if(S&&S.pts){g.font='11px system-ui';g.fillStyle=css('--pt');S.pts.forEach(p=>{const A=T([p.x,p.y,p.z]),B=T([p.x,p.y,0]);g.strokeStyle=css('--pt');g.setLineDash([2,3]);g.beginPath();g.moveTo(...A);g.lineTo(...B);g.stroke();g.setLineDash([]);g.beginPath();g.arc(A[0],A[1],4,0,7);g.fill();g.fillText(p.n,A[0]+6,A[1]-4)})}
  // braco: alvo (tracejado) e atual (cheio)
  const arm=(k,col,wd,dash)=>{const P=k.pts;for(let i=0;i<P.length-1;i++)line(P[i],P[i+1],col,wd,dash);
    const T5=P[5],P4=P[4],dir=[T5[0]-P4[0],T5[1]-P4[1],T5[2]-P4[2]],w=(6+22*openFrac)/2,pp=k.perp;
    for(const sg of[-1,1]){const base=[P4[0]+dir[0]*.72+sg*w*pp[0],P4[1]+dir[1]*.72+sg*w*pp[1],P4[2]+dir[2]*.72];line(base,[T5[0]+sg*w*pp[0],T5[1]+sg*w*pp[1],T5[2]],col,wd,dash)}
    if(!dash){g.fillStyle=col;P.slice(2,5).forEach(p=>{const A=T(p);g.beginPath();g.arc(A[0],A[1],wd*1.2,0,7);g.fill()})}};
  if(ghost)arm(ghost,css('--ghost'),2,[5,4]);
  arm(cur,css('--arm'),id==='v34'?5:3.5);
}
function draw(){
  if(!S||!M)return;
  const cur=fk(S.j.slice(0,4).map(j=>j.a));
  const tg=S.j.slice(0,4).map((j,i)=>sliders[i]&&drag===i?+sliders[i][0].s.value:j.t);
  const moving=tg.some((t,i)=>Math.abs(t-S.j[i].a)>0.6);
  const ghost=moving?fk(tg):null;
  const g5=S.j[5].a,of=M.gA===M.gF?0.5:Math.max(0,Math.min(1,(g5-M.gF)/(M.gA-M.gF)));
  for(const id in VIEWS)drawView(id,cur,ghost,of);
}

// ===================== tela =====================
function status(ok){$('dot').className='dot'+(ok?' on':'');$('stt').textContent=ok?(S&&S.engaged?'servos ligados':'servos soltos'):'sem conexão'}
const PICK=['Abrindo a garra','Indo para cima do objeto','Descendo','Fechando a garra','Subindo','Indo para cima do destino','Descendo','Soltando','Subindo'];
function render(){
  if(!S)return;status(true);
  if(M&&S.j&&(!sliders[0]||S.j.length!==Object.keys(sliders).length))buildJoints();
  S.j.forEach((j,i)=>{if(drag===i||queue[i]!==undefined||!sliders[i])return;sliders[i].forEach(o=>{o.s.value=j.t;o.v.textContent=Math.round(j.t)+'°'})});
  $('bEng').textContent=S.engaged?'Ligados ✓':'Ligar servos';
  $('spv').textContent=S.speed+'%';if(document.activeElement!==$('speed'))$('speed').value=S.speed;
  const t=S.tcp;$('tcp').textContent=`ponta: x ${t.x.toFixed(0)}  y ${t.y.toFixed(0)}  z ${t.z.toFixed(0)} mm`;
  $('phi').textContent=Math.abs(t.phi+90)<5?'garra para baixo':`garra a ${t.phi.toFixed(0)}°`;
  $('wcal').textContent=S.cal?'':'Sem calibração: o desenho é aproximado e o movimento em XYZ fica bloqueado.';
  $('werr').textContent=!S.pca?'⚠ PCA9685 não encontrado no I²C: confira SDA/SCL, 3V3 e GND.':(S.err?('⚠ '+S.err):'');
  // pontos
  const pl=$('pts');pl.innerHTML=S.pts.length?'':'<span style="color:var(--mute);font-size:14px">Nenhum ponto ainda. Leve a garra até o lugar e toque em “Salvar ponto aqui”.</span>';
  S.pts.forEach(p=>{const e=document.createElement('div');e.className='pt';
    e.innerHTML=`<b></b><span>${p.x.toFixed(0)}, ${p.y.toFixed(0)}, ${p.z.toFixed(0)}</span><button class="sm" data-go="${p.i}">Ir</button><button class="sm" data-del="${p.i}">×</button>`;
    e.querySelector('b').textContent=p.n;pl.appendChild(e)});
  for(const id of['selA','selB']){const el=$(id),v=el.value;el.innerHTML='';S.pts.forEach(p=>{const o=document.createElement('option');o.value=p.i;o.textContent=p.n;el.appendChild(o)});if([...el.options].some(o=>o.value===v))el.value=v}
  if(!$('selB').dataset.touched&&S.pts.length>1&&$('selB').value===$('selA').value)$('selB').value=S.pts[1].i;
  // progresso da tarefa
  let pr='';if(S.seq.run){pr=task==='pick'&&PICK[S.seq.i]?`Passo ${S.seq.i+1} de ${S.seq.n}: ${PICK[S.seq.i]}`:'Movendo…'}else if(task==='pick')pr=S.err?'Parou.':'Concluído ✓';
  $('prog').textContent=pr;
  draw();renderCal();
}

// ===================== calibracao =====================
// [titulo, instrucao, juntas que aparecem, indice em M.raw (null = varios)]
const CAL=[
 ['1. Braço todo em pé','Ombro, cotovelo e punho alinhados apontando para cima, garra também para cima. Ajuste o giro do punho para os dedos abrirem para os lados.',[1,2,3,4],0],
 ['2. Base para a frente','Braço apontando reto para a frente (para a face com a logo da UFMT), paralelo às laterais da caixa.',[0],1],
 ['3. Base 90° para a esquerda','Gire só a base até o braço ficar paralelo à face da frente, apontando para a esquerda (vista de trás do braço).',[0],2],
 ['4. Ombro na horizontal','Com cotovelo e punho retos como no passo 1, abaixe só o ombro até o braço ficar na horizontal, para a frente.',[1],3],
 ['5. Cotovelo a 90°','Volte o ombro para cima (passo 1) e dobre só o cotovelo até o antebraço ficar na horizontal, para a frente.',[1,2],4],
 ['6. Punho a 90°','Com o braço em pé (passo 1), dobre só o punho até a garra ficar na horizontal, para a frente.',[2,3],5],
 ['7. Garra aberta','Abra a garra até a abertura máxima útil.',[5],6],
 ['8. Garra fechada','Feche a garra até os dedos se tocarem, sem forçar o servo.',[5],7],
];
let calStep=0;
function buildCal(){const box=$('calList');box.innerHTML='';
  CAL.forEach((c,k)=>{const d=document.createElement('div');d.className='cal';d.id='cal'+k;
    d.innerHTML=`<div class="t"><span>${c[0]}</span><span class="no" id="cs${k}">pendente</span></div><p>${c[1]}</p><div class="cs"></div><div class="row"><button class="pri sm" data-mark="${k+1}">Registrar</button><button class="sm" data-open="${k}">Mostrar sliders</button></div>`;
    box.appendChild(d)});
  openCal(calStep)}
function openCal(k){calStep=k;for(const i in sliders)sliders[i]=sliders[i].filter(o=>o.s.isConnected);CAL.forEach((c,i)=>{const d=$('cal'+i);if(!d)return;d.classList.toggle('cur',i===k);const cs=d.querySelector('.cs');cs.innerHTML='';
  if(i===k&&S)c[2].forEach(j=>cs.appendChild(sliderRow(j)))});
  for(const i in sliders)sliders[i]=sliders[i].filter(o=>o.s.isConnected);}
function renderCal(){if(!M||!M.raw)return;CAL.forEach((c,k)=>{const el=$('cs'+k);if(!el)return;const v=M.raw[c[3]];el.textContent=v===null?'pendente':'✓ servo '+v.toFixed(0)+'°';el.className=v===null?'no':'ok'})}
$('calList').addEventListener('click',async e=>{const m=e.target.closest('[data-mark]'),o=e.target.closest('[data-open]');
  if(m){await act('cal/mark?p='+m.dataset.mark,'Registrado');const n=+m.dataset.mark;if(n<CAL.length)openCal(n);await poll()}
  if(o)openCal(+o.dataset.open)});
$('bCalReset').onclick=()=>{if(confirmReset())act('cal/reset','Calibração apagada')};
function confirmReset(){const b=$('bCalReset');if(b.dataset.arm){delete b.dataset.arm;b.textContent='Apagar calibração';return true}b.dataset.arm=1;b.textContent='Toque de novo para confirmar';setTimeout(()=>{delete b.dataset.arm;b.textContent='Apagar calibração'},3000);return false}

// ===================== botoes =====================
$('tabs').onclick=e=>{const b=e.target.closest('button');if(!b)return;document.querySelectorAll('.tabs button').forEach(x=>x.classList.toggle('on',x===b));document.querySelectorAll('.tab').forEach(t=>t.classList.toggle('on',t.id===b.dataset.t))};
$('bStop').onclick=()=>act('stop');$('bPStop').onclick=()=>act('stop');
$('bEng').onclick=()=>act('engage');$('bRelax').onclick=()=>act('relax');$('bHome').onclick=()=>act('home');
let spT;$('speed').oninput=()=>{$('spv').textContent=$('speed').value+'%';clearTimeout(spT);spT=setTimeout(()=>act('speed?v='+$('speed').value),120)};
document.querySelector('.steps').onclick=e=>{const b=e.target.closest('[data-s]');if(!b)return;jogStep=+b.dataset.s;document.querySelectorAll('.steps button').forEach(x=>x.classList.toggle('on',x===b))};
document.querySelector('.jog').onclick=e=>{const b=e.target.closest('[data-j]');if(!b)return;const j=b.dataset.j,s=jogStep;task=null;
  if(j==='g'){const fech=S.j[5].a<(M.gA+M.gF)/2===(M.gF<M.gA);act('grip?c='+(fech?0:1));return}
  if(j[0]==='r'){act('jogb?d='+(j[2]==='+'?1:-1)*s);return}
  const d={x:0,y:0,z:0};d[j[0]]=(j[1]==='+'?1:-1)*s;act(`jog?dx=${d.x}&dy=${d.y}&dz=${d.z}`)};
$('bPt').onclick=()=>{act('pt/save?nome='+encodeURIComponent($('ptName').value.trim()),'Ponto salvo');$('ptName').value=''};
$('pts').onclick=e=>{const g=e.target.closest('[data-go]'),d=e.target.closest('[data-del]');task=null;if(g)act('pt/go?i='+g.dataset.go+'&h='+(+$('hAp').value||40));if(d)act('pt/del?i='+d.dataset.del)};
$('selB').onchange=()=>$('selB').dataset.touched=1;
$('bPick').onclick=()=>{if($('selA').value===$('selB').value){msg('Escolha pontos diferentes para A e B');return}task='pick';act(`pick?a=${$('selA').value}&b=${$('selB').value}&h=${+$('hAp').value||40}`)};

// ===================== atualizacao periodica =====================
async function poll(){try{if(!busy){if(!M)M=await api('model');const d=await api('state');S=d;render()}}catch(e){status(false)}}
async function loop(){await poll();const moving=S&&(S.seq.run||S.j.some(j=>Math.abs(j.a-j.t)>0.5));setTimeout(loop,moving?180:700)}
loop();
setInterval(()=>{if(Date.now()-lastOk>2500)status(false)},1000);
window.addEventListener('resize',draw);
</script>
</body>
</html>
```

## 8.2 v2 para ESP8266 — pasta `braco_esp8266_ik`

`kin.h`, `tasks.h` e `motion.h` são idênticos aos da 8.1. O `pagina.html` só muda o título ("Braço ESP8266").

### braco_esp8266_ik.ino
`braco_esp8266_ik/braco_esp8266_ik.ino`

```cpp
/*
  ==========================================================================================
  Braco ESP - versao 2 PARA ESP8266 (NodeMCU): visualizacao, calibracao, cinematica e
  "pegar e levar"
  ==========================================================================================

  ESTA E A ADAPTACAO PARA ESP8266 da pasta braco_esp32_ik. A logica (kin.h, tasks.h,
  motion.h) e a pagina sao as mesmas. O que mudou:
  - Wi-Fi/servidor: ESP8266WiFi + ESP8266WebServer (no lugar de WiFi + WebServer do ESP32).
  - Memoria: calibracao e pontos ficam na EEPROM emulada (no lugar de Preferences).
  - Pinos I2C: SDA = D2 (GPIO4), SCL = D1 (GPIO5). OE do PCA9685 = D5 (GPIO14).
  - Rede Wi-Fi: "BracoESP8266".
  Quando o ESP32 chegar, use a pasta braco_esp32_ik (a calibracao precisa ser refeita la).

  LIGACAO (NodeMCU)
    D2 (GPIO4)  -> PCA9685 SDA        D1 (GPIO5) -> PCA9685 SCL
    3V3         -> PCA9685 VCC        D5 (GPIO14) -> PCA9685 OE (opcional)
    GND comum entre NodeMCU, PCA9685 e conversor.
    Conversor (6,0 V) -> PCA9685 V+  e  NodeMCU VIN.
    Nao use D3, D4 e D8 para nada: eles decidem como a placa liga.

  O QUE MUDOU EM RELACAO A VERSAO 1 (pasta braco_esp32)
  ------------------------------------------------------
  - A pagina desenha o braco em 3 vistas (lado, cima e 3/4) acompanhando os sliders.
  - CALIBRACAO guiada: voce posiciona o braco em poses conhecidas (todo em pe, base para a
    frente, ombro na horizontal...) e o ESP32 aprende a relacao entre o comando de cada servo
    e o angulo real da junta. Fica salva na memoria.
  - CINEMATICA: com a calibracao, o ESP32 sabe onde esta a ponta da garra (x, y, z em mm) e
    consegue o caminho inverso: dado um ponto, calcula os angulos com a garra apontando para
    BAIXO (pegar de cima). Arquivo kin.h.
  - MOVIMENTO EM XYZ: botoes para mover a ponta em X, Y e Z em linha reta (jog), usados para
    ENSINAR pontos: leve a garra ate o lugar e toque "Salvar ponto".
  - TAREFA "pegar e levar": escolha o ponto de pegar (A) e o de soltar (B). O braco abre a garra,
    vai por cima de A, desce reto, fecha, sobe, vai por cima de B, desce, solta e sobe.
    Arquivo tasks.h.
  - As poses por juntas da versao 1 sairam desta versao (os pontos ensinados as substituem).

  LIMITES IMPORTANTES
  -------------------
  - Servos de hobby nao informam a posicao real: o desenho e a posicao XYZ sao o que o braco
    DEVERIA estar fazendo. Se ele travar ou ceder com peso, nada percebe.
  - O giro do punho vem ANTES da inclinacao na montagem deste braco. Com a garra para baixo,
    o giro fica fixo no neutro e quem orienta os dedos e a base: os dedos sempre abrem
    perpendiculares a direcao do braco.
  - Ao ligar, o firmware ainda assume que o braco esta na pose "home" (ver versao 1).
  - Precisao esperada com MG996R: alguns mm ate ~1 cm.

  ARQUIVOS
  --------
  braco_esp32_ik.ino -> este: Wi-Fi, rotas HTTP, servos, calibracao, pontos, loop.
  motion.h           -> rampa de velocidade das juntas (igual a versao 1).
  kin.h              -> cinematica direta/inversa e mapeamento servo <-> junta (testado no PC).
  tasks.h            -> movimentos em linha reta e sequencia "pegar e levar" (testado no PC).
  pagina.h / .html   -> pagina de controle com as 3 vistas.

  GRAVACAO: placa "NodeMCU 1.0 (ESP-12E Module)" no Arduino IDE.
  Bibliotecas: pacote "esp8266 by ESP8266 Community" + "Adafruit PWM Servo Driver Library".
*/
#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include <EEPROM.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include "motion.h"
#include "kin.h"
#include "tasks.h"
#include "pagina.h"

// ========================================================================================
// CONFIGURACAO
// ========================================================================================
const char* AP_SSID = "BracoESP8266";
const char* AP_PASS = "braco1234";
#define SDA_PIN 4      // D2
#define SCL_PIN 5      // D1
#define OE_PIN  14     // D5 (-1 se nao ligar o OE)
#define PCA_ADDR 0x40

// Juntas: nome, canal PCA9685, min, max (graus de SERVO), home, pulso 0 grau, pulso 180, graus/s.
// Na versao 2 os limites ficam abertos (0..180) para a calibracao conseguir alcancar as poses
// de referencia. Depois de calibrar, aperte-os se alguma junta bater em algo.
const JointCfg CFG[] = {
  {"Base",        0,   0, 180,  90, 500, 2500, 90},
  {"Ombro",       1,   0, 180,  90, 500, 2500, 60},
  {"Cotovelo",    2,   0, 180,  90, 500, 2500, 60},
  {"Punho",       3,   0, 180,  90, 500, 2500, 120},
  {"Giro punho",  4,   0, 180,  90, 500, 2500, 120},
  {"Garra",       5,   0, 180,  60, 500, 2500, 120},
};
const int NJ = 6;
enum { J_BASE = 0, J_OMBRO, J_COTOVELO, J_PUNHO, J_GIRO, J_GARRA };

ArmModel MODEL;                // medidas do braco (kin.h), tiradas do Fusion

// Caixa da base no sistema do robo (mm) - usada para nao deixar a garra descer em cima dela
const float BOX_X0 = -70, BOX_X1 = 84, BOX_Y = 56, BOX_H = 56, BOX_MARGEM = 15;
const int NPTS = 12;           // quantos pontos ensinados cabem na memoria
// ========================================================================================

Adafruit_PWMServoDriver pwm(PCA_ADDR, Wire);
ESP8266WebServer server(80);

// EEPROM (emulada na flash): [assinatura][calibracao][pontos]
const uint32_t EE_MAGIC = 0x5E7A0002;
const int EE_CAL = 4, EE_PTS = 128, EE_SIZE = 1024;

Joint J[NJ];
bool engaged = false, pcaOk = false;
float speedPct = 40;
uint32_t lastTick = 0;
String lastErr = "";

// ---------------------------- calibracao ----------------------------
// Valores de servo registrados em cada passo do assistente. NAN = ainda nao registrado.
struct CalRaw {
  float vert[4];        // passo 1: braco todo em pe -> ombro, cotovelo, punho e giro (neutro)
  float baseFrente;     // passo 2: base apontando para a frente        (q0 = 0)
  float baseEsq;        // passo 3: base apontando para a esquerda      (q0 = +90)
  float ombroHoriz;     // passo 4: braco (ombro->cotovelo) na horizontal (q1 = 0)
  float cotov90;        // passo 5: antebraco dobrado 90 graus para a frente (q2 = -90)
  float punho90;        // passo 6: garra dobrada 90 graus para a frente (q3 = -90)
  float garraAberta;    // passo 7
  float garraFechada;   // passo 8
} calRaw;
JointCal cal[4];        // mapeamento calculado para base, ombro, cotovelo, punho
bool calOk[4] = {false, false, false, false};
float giroNeutro = 90, garraAberta = 60, garraFechada = 110;

void calCompute() {
  calOk[0] = !isnan(calRaw.baseFrente) && !isnan(calRaw.baseEsq) && cal[0].fromTwo(calRaw.baseFrente, 0, calRaw.baseEsq, 90);
  calOk[1] = !isnan(calRaw.vert[0]) && !isnan(calRaw.ombroHoriz) && cal[1].fromTwo(calRaw.vert[0], 90, calRaw.ombroHoriz, 0);
  calOk[2] = !isnan(calRaw.vert[1]) && !isnan(calRaw.cotov90) && cal[2].fromTwo(calRaw.vert[1], 0, calRaw.cotov90, -90);
  calOk[3] = !isnan(calRaw.vert[2]) && !isnan(calRaw.punho90) && cal[3].fromTwo(calRaw.vert[2], 0, calRaw.punho90, -90);
  // sem calibracao: palpite (servo 90 = pose em pe, sinal positivo) so para o desenho funcionar
  if (!calOk[0]) { cal[0].sA = 90; cal[0].qA = 0;  cal[0].k = 1; }
  if (!calOk[1]) { cal[1].sA = 90; cal[1].qA = 90; cal[1].k = 1; }
  if (!calOk[2]) { cal[2].sA = 90; cal[2].qA = 0;  cal[2].k = 1; }
  if (!calOk[3]) { cal[3].sA = 90; cal[3].qA = 0;  cal[3].k = 1; }
  if (!isnan(calRaw.vert[3])) giroNeutro = calRaw.vert[3];
  if (!isnan(calRaw.garraAberta)) garraAberta = calRaw.garraAberta;
  if (!isnan(calRaw.garraFechada)) garraFechada = calRaw.garraFechada;
}
bool calibrado() { return calOk[0] && calOk[1] && calOk[2] && calOk[3]; }
void calReset() {
  for (int i = 0; i < 4; i++) calRaw.vert[i] = NAN;
  calRaw.baseFrente = calRaw.baseEsq = calRaw.ombroHoriz = calRaw.cotov90 = calRaw.punho90 = NAN;
  calRaw.garraAberta = calRaw.garraFechada = NAN;
}
void calSave() { EEPROM.put(0, EE_MAGIC); EEPROM.put(EE_CAL, calRaw); EEPROM.commit(); }
void calLoad() {
  calReset();
  uint32_t m = 0; EEPROM.get(0, m);
  if (m == EE_MAGIC) EEPROM.get(EE_CAL, calRaw);
  calCompute();
}

// ---------------------------- pontos ensinados ----------------------------
struct Ponto { char nome[16]; float x, y, z; bool usado; };
Ponto pts[NPTS];
void ptsSave() { EEPROM.put(0, EE_MAGIC); EEPROM.put(EE_CAL, calRaw); EEPROM.put(EE_PTS, pts); EEPROM.commit(); }
void ptsLoad() {
  memset(pts, 0, sizeof(pts));
  uint32_t m = 0; EEPROM.get(0, m);
  if (m == EE_MAGIC) EEPROM.get(EE_PTS, pts);
}

// ---------------------------- saidas dos servos ----------------------------
void writeJoint(int i) { pwm.writeMicroseconds(CFG[i].ch, J[i].pulseUs()); }
void releaseJoint(int i) { J[i].on = false; pwm.setPWM(CFG[i].ch, 0, 4096); }
Sequencer seq;

void engageAll() {
  if (OE_PIN >= 0) digitalWrite(OE_PIN, LOW);
  for (int i = 0; i < NJ; i++) if (!J[i].on) { J[i].on = true; writeJoint(i); }
  engaged = true;
}
void stopAll() { seq.stop(); for (int i = 0; i < NJ; i++) J[i].tgt = J[i].cur; }
void relaxAll() { stopAll(); for (int i = 0; i < NJ; i++) releaseJoint(i); engaged = false; }

// ---------------------------- cinematica com o braco real ----------------------------
void qAtual(float q[4]) { for (int i = 0; i < 4; i++) q[i] = cal[i].toQ(J[i].cur); }

// Implementacao do ArmIface (tasks.h) usando os servos de verdade.
struct BracoReal : ArmIface {
  bool atTarget() override {
    for (int i = 0; i < NJ; i++) if (J[i].on && !J[i].atTarget(0.6f)) return false;
    return true;
  }
  Vec3 tcp() override { float q[4]; qAtual(q); return fk(MODEL, q); }
  bool moveTcp(const Vec3& p) override {
    if (!calibrado()) { lastErr = "calibre o braco antes de mover em XYZ"; return false; }
    if (p.z < 0) { lastErr = "ponto abaixo da mesa"; return false; }
    if (p.x > BOX_X0 - BOX_MARGEM && p.x < BOX_X1 + BOX_MARGEM && fabsf(p.y) < BOX_Y + BOX_MARGEM && p.z < BOX_H + BOX_MARGEM) {
      lastErr = "ponto em cima da caixa da base"; return false;
    }
    float q[4];
    if (!ikDown(MODEL, p, q)) { lastErr = "ponto fora do alcance do braco"; return false; }
    float s[4];
    for (int i = 0; i < 4; i++) {
      s[i] = cal[i].toS(q[i]);
      if (s[i] < CFG[i].minDeg || s[i] > CFG[i].maxDeg) {
        lastErr = String("limite do servo: ") + CFG[i].name + " precisaria de " + String(s[i], 0) + " graus";
        return false;
      }
    }
    if (!engaged) engageAll();
    for (int i = 0; i < 4; i++) J[i].setTarget(s[i]);
    J[J_GIRO].setTarget(giroNeutro);                       // com a garra para baixo, giro no neutro
    return true;
  }
  void setGrip(bool fechada) override { if (!engaged) engageAll(); J[J_GARRA].setTarget(fechada ? garraFechada : garraAberta); }
} braco;

float velMmS() { return speedPct * 1.2f; }                  // 100% = 120 mm/s

// Inicia uma sequencia ja montada em "seq"
void iniciaSeq() { lastErr = ""; if (!engaged) engageAll(); seq.start(braco, millis(), velMmS()); if (seq.error) lastErr = seq.error; }

// ========================================================================================
// API HTTP
//   /api/state, /api/model                         estado e medidas/calibracao (JSON)
//   /api/move?j0=..j5=   /api/speed?v=   /api/home   /api/engage   /api/relax   /api/stop
//   /api/jog?dx=&dy=&dz=  move a ponta em linha reta (mm, relativo)
//   /api/jogb?d=          gira a base d graus mantendo distancia e altura
//   /api/movel?x=&y=&z=   vai em linha reta ate um ponto absoluto
//   /api/grip?c=1|0       fecha / abre a garra
//   /api/pt/save?nome=    salva a posicao atual da ponta como ponto ensinado
//   /api/pt/del?i=   /api/pt/go?i=&h=   (go: vai por cima do ponto e desce reto)
//   /api/pick?a=&b=&h=    pegar no ponto a e levar ao ponto b (h = altura de aproximacao)
//   /api/cal/mark?p=1..8  registra o passo p da calibracao   /api/cal/reset
// ========================================================================================
void addF(String& s, const char* k, float v, int d = 1) { s += '"'; s += k; s += "\":"; s += isnan(v) ? String("null") : String(v, d); }

void sendState() {
  float q[4]; qAtual(q); float phi; Vec3 t = fk(MODEL, q, nullptr, &phi);
  String s; s.reserve(1600);
  s += "{\"pca\":"; s += pcaOk ? '1' : '0';
  s += ",\"engaged\":"; s += engaged ? '1' : '0';
  s += ",\"speed\":"; s += (int)speedPct;
  s += ",\"cal\":"; s += calibrado() ? '1' : '0';
  s += ",\"calOk\":["; for (int i = 0; i < 4; i++) { if (i) s += ','; s += calOk[i] ? '1' : '0'; } s += ']';
  s += ",\"tcp\":{"; addF(s, "x", t.x); s += ','; addF(s, "y", t.y); s += ','; addF(s, "z", t.z); s += ','; addF(s, "phi", phi); s += '}';
  s += ",\"q\":["; for (int i = 0; i < 4; i++) { if (i) s += ','; s += String(q[i], 1); } s += ']';
  s += ",\"seq\":{\"run\":"; s += seq.running ? '1' : '0'; s += ",\"i\":"; s += seq.cur; s += ",\"n\":"; s += seq.n; s += '}';
  s += ",\"err\":\""; s += lastErr; s += '"';
  s += ",\"j\":[";
  for (int i = 0; i < NJ; i++) {
    if (i) s += ',';
    s += "{\"n\":\""; s += CFG[i].name; s += "\",\"min\":"; s += (int)CFG[i].minDeg; s += ",\"max\":"; s += (int)CFG[i].maxDeg;
    s += ",\"a\":"; s += String(J[i].cur, 1); s += ",\"t\":"; s += String(J[i].tgt, 1); s += '}';
  }
  s += "],\"pts\":[";
  bool first = true;
  for (int i = 0; i < NPTS; i++) if (pts[i].usado) {
    if (!first) s += ',';
    first = false;
    s += "{\"i\":"; s += i; s += ",\"n\":\""; s += pts[i].nome; s += "\",";
    addF(s, "x", pts[i].x); s += ','; addF(s, "y", pts[i].y); s += ','; addF(s, "z", pts[i].z); s += '}';
  }
  s += "]}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json; charset=utf-8", s);
}

void sendModel() {
  String s; s.reserve(900);
  s += "{"; addF(s, "a", MODEL.a); s += ','; addF(s, "h1", MODEL.h1); s += ',';
  addF(s, "L1", MODEL.L1); s += ','; addF(s, "L2", MODEL.L2); s += ','; addF(s, "L3", MODEL.L3);
  s += ",\"box\":["; s += String(BOX_X0, 0); s += ','; s += String(BOX_X1, 0); s += ','; s += String(BOX_Y, 0); s += ','; s += String(BOX_H, 0); s += ']';
  s += ",\"cal\":[";
  for (int i = 0; i < 4; i++) { if (i) s += ','; s += '{'; addF(s, "sA", cal[i].sA, 2); s += ','; addF(s, "qA", cal[i].qA, 2); s += ','; addF(s, "k", cal[i].k, 4); s += ",\"ok\":"; s += calOk[i] ? '1' : '0'; s += '}'; }
  s += "],\"raw\":[";
  float r[] = {calRaw.vert[0], calRaw.baseFrente, calRaw.baseEsq, calRaw.ombroHoriz, calRaw.cotov90, calRaw.punho90, calRaw.garraAberta, calRaw.garraFechada};
  for (int i = 0; i < 8; i++) { if (i) s += ','; s += isnan(r[i]) ? String("null") : String(r[i], 1); }
  s += "]";
  s += ','; addF(s, "giro", giroNeutro); s += ','; addF(s, "gA", garraAberta); s += ','; addF(s, "gF", garraFechada);
  s += "}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json; charset=utf-8", s);
}

float argF(const char* k, float def = 0) { return server.hasArg(k) ? server.arg(k).toFloat() : def; }

void handleMove() {
  for (int i = 0; i < NJ; i++) {
    String k = "j" + String(i);
    if (server.hasArg(k)) { if (!engaged) engageAll(); seq.stop(); J[i].setTarget(server.arg(k).toFloat()); }
  }
  sendState();
}

// move em linha reta ate p (uma sequencia de 1 passo)
void linha(Vec3 p) { seq.clear(); seq.add({ST_LIN, p, false, 0}); iniciaSeq(); }

void setupRoutes() {
  server.on("/", HTTP_GET, []() { server.send_P(200, "text/html; charset=utf-8", PAGINA); });
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/model", HTTP_GET, sendModel);
  server.on("/api/move", HTTP_GET, handleMove);
  server.on("/api/speed", HTTP_GET, []() { float v = argF("v", 40); speedPct = v < 5 ? 5 : (v > 100 ? 100 : v); sendState(); });
  server.on("/api/home", HTTP_GET, []() { seq.stop(); if (!engaged) engageAll(); for (int i = 0; i < NJ; i++) J[i].setTarget(CFG[i].homeDeg); sendState(); });
  server.on("/api/engage", HTTP_GET, []() { engageAll(); sendState(); });
  server.on("/api/relax", HTTP_GET, []() { relaxAll(); sendState(); });
  server.on("/api/stop", HTTP_GET, []() { stopAll(); sendState(); });

  server.on("/api/jog", HTTP_GET, []() {
    Vec3 t = braco.tcp();
    linha(v3(t.x + argF("dx"), t.y + argF("dy"), t.z + argF("dz")));
    sendState();
  });
  server.on("/api/jogb", HTTP_GET, []() {      // gira a base mantendo raio e altura
    Vec3 t = braco.tcp(); float r = sqrtf(t.x * t.x + t.y * t.y), a = atan2f(t.y, t.x) + deg2rad(argF("d"));
    seq.clear(); seq.add({ST_JNT, v3(r * cosf(a), r * sinf(a), t.z), false, 0}); iniciaSeq();
    sendState();
  });
  server.on("/api/movel", HTTP_GET, []() { linha(v3(argF("x"), argF("y"), argF("z"))); sendState(); });
  server.on("/api/grip", HTTP_GET, []() { braco.setGrip(argF("c") > 0.5f); sendState(); });

  server.on("/api/pt/save", HTTP_GET, []() {
    int k = -1; for (int i = 0; i < NPTS; i++) if (!pts[i].usado) { k = i; break; }
    if (k < 0) lastErr = "memoria de pontos cheia";
    else if (!calibrado()) lastErr = "calibre antes de ensinar pontos";
    else {
      Vec3 t = braco.tcp();
      String nome = server.hasArg("nome") && server.arg("nome").length() ? server.arg("nome") : String("P") + String(k + 1);
      strncpy(pts[k].nome, nome.c_str(), 15); pts[k].nome[15] = 0;
      for (char* c = pts[k].nome; *c; c++) if (*c == '"' || *c == '\\') *c = '_';   // nao quebrar o JSON
      pts[k].x = t.x; pts[k].y = t.y; pts[k].z = t.z; pts[k].usado = true; ptsSave(); lastErr = "";
    }
    sendState();
  });
  server.on("/api/pt/del", HTTP_GET, []() { int k = (int)argF("i", -1); if (k >= 0 && k < NPTS) { pts[k].usado = false; ptsSave(); } sendState(); });
  server.on("/api/pt/go", HTTP_GET, []() {
    int k = (int)argF("i", -1); float h = argF("h", 40);
    if (k >= 0 && k < NPTS && pts[k].usado) {
      Vec3 p = v3(pts[k].x, pts[k].y, pts[k].z);
      seq.clear(); seq.add({ST_JNT, v3(p.x, p.y, p.z + h), false, 0}); seq.add({ST_LIN, p, false, 0}); iniciaSeq();
    }
    sendState();
  });
  server.on("/api/pick", HTTP_GET, []() {
    int a = (int)argF("a", -1), b = (int)argF("b", -1); float h = argF("h", 40);
    if (a < 0 || b < 0 || a >= NPTS || b >= NPTS || !pts[a].usado || !pts[b].usado) lastErr = "escolha os pontos A e B";
    else {
      buildPickPlace(seq, v3(pts[a].x, pts[a].y, pts[a].z), v3(pts[b].x, pts[b].y, pts[b].z), h, 500);
      iniciaSeq();
    }
    sendState();
  });

  server.on("/api/cal/mark", HTTP_GET, []() {
    int p = (int)argF("p", 0);
    switch (p) {
      case 1: for (int i = 0; i < 3; i++) calRaw.vert[i] = J[J_OMBRO + i].cur; calRaw.vert[3] = J[J_GIRO].cur; break;
      case 2: calRaw.baseFrente = J[J_BASE].cur; break;
      case 3: calRaw.baseEsq = J[J_BASE].cur; break;
      case 4: calRaw.ombroHoriz = J[J_OMBRO].cur; break;
      case 5: calRaw.cotov90 = J[J_COTOVELO].cur; break;
      case 6: calRaw.punho90 = J[J_PUNHO].cur; break;
      case 7: calRaw.garraAberta = J[J_GARRA].cur; break;
      case 8: calRaw.garraFechada = J[J_GARRA].cur; break;
    }
    calCompute(); calSave(); sendModel();
  });
  server.on("/api/cal/reset", HTTP_GET, []() { calReset(); calCompute(); calSave(); sendModel(); });
  server.onNotFound([]() { server.send(404, "text/plain", "nao encontrado"); });
}

// ========================================================================================
// SETUP / LOOP
// ========================================================================================
void setup() {
  Serial.begin(115200);
  if (OE_PIN >= 0) { pinMode(OE_PIN, OUTPUT); digitalWrite(OE_PIN, HIGH); }
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.beginTransmission(PCA_ADDR);
  pcaOk = (Wire.endTransmission() == 0);
  if (pcaOk) {
    pwm.begin(); Wire.setClock(400000); pwm.setOscillatorFrequency(27000000); pwm.setPWMFreq(50);
    for (int i = 0; i < 16; i++) pwm.setPWM(i, 0, 4096);
  } else Serial.println("PCA9685 NAO encontrado - confira SDA/SCL/alimentacao");

  for (int i = 0; i < NJ; i++) J[i].init(CFG[i]);
  EEPROM.begin(EE_SIZE);
  static_assert(EE_CAL + sizeof(CalRaw) <= EE_PTS, "calibracao nao cabe antes dos pontos");
  static_assert(EE_PTS + sizeof(pts) <= EE_SIZE, "pontos nao cabem na EEPROM");
  calLoad();
  ptsLoad();

  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  Serial.print("Wi-Fi: "); Serial.print(AP_SSID); Serial.print("  IP: "); Serial.println(WiFi.softAPIP());
  setupRoutes();
  server.begin();
  lastTick = millis();
}

void loop() {
  server.handleClient();
  uint32_t now = millis();
  if (now - lastTick >= 20) {                          // 50 Hz
    float dt = (now - lastTick) / 1000.0f; lastTick = now;
    seq.update(braco, now, dt, velMmS());              // novos alvos (linha reta / tarefa)
    if (seq.error && lastErr.length() == 0) lastErr = seq.error;
    // Em linha reta a velocidade ja vem do proprio caminho, entao as juntas podem ir no maximo.
    // Nos outros casos (sliders, deslocamentos JNT) vale a velocidade escolhida no app.
    bool emLinha = seq.running && seq.cur >= 0 && seq.steps[seq.cur].type == ST_LIN;
    float scale = emLinha ? 1.0f : speedPct / 100.0f;
    for (int i = 0; i < NJ; i++) if (J[i].step(dt, scale) && pcaOk) writeJoint(i);
  }
}
```

## 8.3 v1 para ESP32 — pasta `braco_esp32` (sliders + poses, sem cinemática)

`motion.h` é idêntico ao da 8.1.

### braco_esp32.ino
`braco_esp32/braco_esp32.ino`

```cpp
/*
  ==========================================================================================
  Braco robotico com ESP32 + PCA9685 - controle pelo celular (pagina web)
  ==========================================================================================

  O QUE ESTE CODIGO FAZ
  ---------------------
  1. O ESP32 cria uma rede Wi-Fi propria (modo Access Point). Nao precisa de roteador.
     Conecte o celular na rede "BracoESP32" (senha "braco1234") e abra http://192.168.4.1
  2. O ESP32 serve a pagina de controle (arquivo pagina.h, gerado a partir de pagina.html).
  3. A pagina conversa com o ESP32 por pedidos HTTP simples (/api/...), sem bibliotecas extras.
  4. O ESP32 comanda os 6 servos pelo PCA9685 (placa de 16 canais PWM ligada no I2C).
  5. O movimento e SUAVIZADO: cada servo anda em direcao ao alvo com velocidade maxima
     limitada (graus/s), em vez de pular direto. A logica disso esta em motion.h.
  6. Ate 10 poses podem ser salvas na memoria flash do ESP32 (continuam la depois de
     desligar) e executadas em sequencia, com pausa e repeticao.

  ARQUIVOS
  --------
  braco_esp32.ino  -> este arquivo: Wi-Fi, rotas HTTP, PCA9685, memoria de poses, loop.
  motion.h         -> logica pura de movimento (rampa de velocidade, limites, sequenciador).
                      Nao depende do Arduino, por isso foi testada no PC.
  pagina.h         -> a pagina web inteira (HTML+CSS+JS) dentro de uma string na flash.
  pagina.html      -> a mesma pagina em arquivo separado, para editar com facilidade.
                      Depois de editar, gere de novo o pagina.h (ver comentario no topo dele).

  COMO GRAVAR
  -----------
  - Arduino IDE: instale o pacote de placas "esp32 by Espressif" e a biblioteca
    "Adafruit PWM Servo Driver Library" (Gerenciador de Bibliotecas).
  - Placa: "ESP32 Dev Module". Desligue a chave da caixa antes de plugar o USB.

  LIGACAO
  -------
  ESP32 GPIO21 -> PCA9685 SDA        ESP32 GPIO22 -> PCA9685 SCL
  ESP32 3V3    -> PCA9685 VCC        ESP32 GPIO4  -> PCA9685 OE (opcional)
  GND do ESP32, do PCA9685 e do conversor: TODOS juntos.
  Conversor (saida 6,0 V, minimo 5 A) -> PCA9685 V+ (borne) e ESP32 VIN.
  Jack DC (7-12 V) -> chave -> entrada do conversor. Capacitor 470-1000 uF no V+ do PCA9685.
  Canais do PCA9685: 0 Base, 1 Ombro, 2 Cotovelo, 3 Punho, 4 Giro do punho, 5 Garra.

  ANTES DE LIGAR OS SERVOS PELA PRIMEIRA VEZ
  ------------------------------------------
  - Deixe o braco na posicao home (90 graus em tudo, garra semiaberta). O firmware assume
    que o braco comeca nessa posicao, porque um servo comum nao informa onde esta.
  - Ajuste os limites min/max da tabela CFG abaixo conforme o curso real do seu braco.
    Os valores atuais sao conservadores, NAO foram medidos no braco montado.

  O QUE AINDA NAO FOI TESTADO: compilacao com o pacote real do ESP32 e o braco funcionando.
  (Testado: logica de motion.h no PC, sintaxe deste arquivo, e a pagina no navegador.)
*/
#include <WiFi.h>                     // Wi-Fi do ESP32 (modo Access Point)
#include <WebServer.h>                // servidor HTTP simples do pacote ESP32
#include <Preferences.h>              // memoria flash nao volatil (NVS) para as poses
#include <Wire.h>                     // I2C para falar com o PCA9685
#include <Adafruit_PWMServoDriver.h>  // driver do PCA9685
#include "motion.h"                   // rampa de movimento + sequenciador de poses
#include "pagina.h"                   // pagina web embutida

// ========================================================================================
// CONFIGURACAO - e aqui que voce ajusta o braco
// ========================================================================================
const char* AP_SSID = "BracoESP32";       // nome da rede Wi-Fi criada pelo ESP32
const char* AP_PASS = "braco1234";        // senha (minimo 8 caracteres)

#define SDA_PIN 21                        // I2C SDA -> PCA9685 SDA
#define SCL_PIN 22                        // I2C SCL -> PCA9685 SCL
#define OE_PIN   4                        // pino OE do PCA9685: HIGH desliga todas as saidas.
                                          // Usado para os servos NAO pularem no boot. -1 se nao ligar.
#define PCA_ADDR 0x40                     // endereco I2C padrao do PCA9685

// Uma linha por junta:
// nome no app, canal no PCA9685, angulo min, angulo max, home, pulso em 0 grau (us),
// pulso em 180 graus (us), velocidade maxima (graus/s, a 100% no app).
// AJUSTE min/max conforme o curso mecanico real (va com calma, em passos pequenos).
// Se um servo vibrar/zumbir nos extremos, estreite o pulso (ex.: 600..2400).
const JointCfg CFG[] = {
  {"Base",        0,   0, 180,  90, 500, 2500, 90},   // MG996R - giro da cintura
  {"Ombro",       1,  30, 150,  90, 500, 2500, 60},   // MG996R (mais lento: carrega o braco todo)
  {"Cotovelo",    2,  30, 150,  90, 500, 2500, 60},   // MG996R
  {"Punho",       3,   0, 180,  90, 500, 2500, 120},  // micro 9g - inclinacao
  {"Giro punho",  4,   0, 180,  90, 500, 2500, 120},  // micro 9g - rotacao
  {"Garra",       5,  20, 110,  60, 500, 2500, 120},  // micro 9g - abre/fecha
};
const int NJ = sizeof(CFG) / sizeof(CFG[0]);   // numero de juntas (6)
const int NPOSES = 10;                         // quantas poses cabem na memoria
// ========================================================================================

Adafruit_PWMServoDriver pwm(PCA_ADDR, Wire);
WebServer server(80);
Preferences prefs;

Joint J[NJ];                 // estado de cada junta (angulo atual, alvo, ligada ou nao)
bool used[NPOSES];           // quais slots de pose estao ocupados
float poseA[NPOSES][NJ];     // angulos de cada pose salva
bool engaged = false;        // true = servos com torque
bool pcaOk = false;          // o PCA9685 respondeu no I2C?
float speedPct = 40;         // velocidade global escolhida no app (5..100 %)
Player player;               // executor da sequencia de poses
uint32_t lastTick = 0;       // ultimo passo do controle de movimento (ms)

// ========================================================================================
// SAIDAS DOS SERVOS
// ========================================================================================
// Envia ao PCA9685 o pulso correspondente ao angulo atual da junta i.
void writeJoint(int i) { pwm.writeMicroseconds(CFG[i].ch, J[i].pulseUs()); }

// Desliga o canal da junta i (pulso "full off"): o servo fica solto, sem torque.
void releaseJoint(int i) { J[i].on = false; pwm.setPWM(CFG[i].ch, 0, 4096); }

// Liga o torque de todos os servos. Cada um comeca no ultimo angulo conhecido
// (no boot, o home), por isso o braco precisa estar no home ao ligar.
void engageAll() {
  if (OE_PIN >= 0) digitalWrite(OE_PIN, LOW);          // habilita as saidas do PCA9685
  for (int i = 0; i < NJ; i++) {
    if (!J[i].on) { J[i].on = true; writeJoint(i); }
  }
  engaged = true;
}

// Botao "Soltar servos": para tudo e tira o torque (da para mover o braco com a mao).
void relaxAll() {
  player.stop();
  for (int i = 0; i < NJ; i++) { J[i].tgt = J[i].cur; releaseJoint(i); }
  engaged = false;
}

// Botao "PARAR": congela cada servo onde esta agora (alvo = posicao atual).
void stopMotion() {
  player.stop();
  for (int i = 0; i < NJ; i++) J[i].tgt = J[i].cur;
}

// Manda todas as juntas para a pose salva k (com a rampa de velocidade normal).
void goPose(int k) {
  if (k < 0 || k >= NPOSES || !used[k]) return;
  if (!engaged) engageAll();
  for (int i = 0; i < NJ; i++) J[i].setTarget(poseA[k][i]);
}

// ========================================================================================
// POSES NA MEMORIA FLASH (Preferences / NVS)
// Cada pose vira uma chave "p0".."p9" com os 6 angulos em float.
// ========================================================================================
void savePoseSlot(int k) {
  for (int i = 0; i < NJ; i++) poseA[k][i] = J[i].cur;   // salva onde o braco ESTA
  used[k] = true;
  char key[8]; snprintf(key, sizeof key, "p%d", k);
  prefs.putBytes(key, poseA[k], sizeof(float) * NJ);
}
void deletePoseSlot(int k) {
  used[k] = false;
  char key[8]; snprintf(key, sizeof key, "p%d", k);
  prefs.remove(key);
}
// Le as poses gravadas no boot. Se o numero de juntas mudar, poses antigas sao ignoradas.
void loadPoses() {
  for (int k = 0; k < NPOSES; k++) {
    char key[8]; snprintf(key, sizeof key, "p%d", k);
    used[k] = (prefs.getBytesLength(key) == sizeof(float) * NJ);
    if (used[k]) prefs.getBytes(key, poseA[k], sizeof(float) * NJ);
  }
}

// ========================================================================================
// API HTTP - a pagina chama estas rotas. Todas respondem com o estado em JSON.
//
//   GET /                 -> pagina de controle
//   GET /api/state        -> estado atual (angulos, poses, velocidade...)
//   GET /api/move?j0=120  -> novo alvo para uma ou mais juntas (j0..j5)
//   GET /api/speed?v=60   -> velocidade global em %
//   GET /api/home         -> todas as juntas para o home
//   GET /api/engage       -> liga o torque     GET /api/relax -> solta os servos
//   GET /api/stop         -> para onde esta
//   GET /api/save         -> salva a pose atual no primeiro slot livre
//   GET /api/go?i=2       -> vai para a pose 2  GET /api/del?i=2 -> apaga a pose 2
//   GET /api/play?loop=1&dwell=600 -> executa as poses em ordem (pausa em ms)
// ========================================================================================

// Monta o JSON de estado na mao (evita depender da biblioteca ArduinoJson).
void sendState() {
  String s; s.reserve(700);
  s += F("{\"pca\":"); s += pcaOk ? '1' : '0';
  s += F(",\"engaged\":"); s += engaged ? '1' : '0';
  s += F(",\"speed\":"); s += (int)speedPct;
  s += F(",\"playing\":"); s += player.playing ? '1' : '0';
  s += F(",\"cur\":"); s += player.idx;                  // pose em execucao (-1 = nenhuma)
  s += F(",\"j\":[");
  for (int i = 0; i < NJ; i++) {
    if (i) s += ',';
    s += F("{\"n\":\""); s += CFG[i].name;               // nome
    s += F("\",\"min\":"); s += (int)CFG[i].minDeg;      // limites (a pagina monta os sliders)
    s += F(",\"max\":"); s += (int)CFG[i].maxDeg;
    s += F(",\"a\":"); s += String(J[i].cur, 1);         // angulo atual
    s += F(",\"t\":"); s += String(J[i].tgt, 1);         // angulo alvo
    s += '}';
  }
  s += F("],\"poses\":[");
  bool first = true;
  for (int k = 0; k < NPOSES; k++) if (used[k]) { if (!first) s += ','; s += k; first = false; }
  s += F("]}");
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json; charset=utf-8", s);
}

// /api/move: aceita qualquer combinacao de j0..j5. Mexer um slider liga os servos
// automaticamente e interrompe uma sequencia em execucao.
void handleMove() {
  for (int i = 0; i < NJ; i++) {
    String name = "j" + String(i);
    if (server.hasArg(name)) {
      float a = server.arg(name).toFloat();
      if (!engaged) engageAll();
      player.stop();
      J[i].setTarget(a);                 // setTarget ja respeita min/max da junta
    }
  }
  sendState();
}

void setupRoutes() {
  server.on("/", HTTP_GET, []() { server.send_P(200, "text/html; charset=utf-8", PAGINA); });
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/move", HTTP_GET, handleMove);
  server.on("/api/speed", HTTP_GET, []() {
    float v = server.arg("v").toFloat();
    speedPct = v < 5 ? 5 : (v > 100 ? 100 : v);
    sendState();
  });
  server.on("/api/home", HTTP_GET, []() {
    player.stop();
    if (!engaged) engageAll();
    for (int i = 0; i < NJ; i++) J[i].setTarget(CFG[i].homeDeg);
    sendState();
  });
  server.on("/api/engage", HTTP_GET, []() { engageAll(); sendState(); });
  server.on("/api/relax", HTTP_GET, []() { relaxAll(); sendState(); });
  server.on("/api/stop", HTTP_GET, []() { stopMotion(); sendState(); });
  server.on("/api/save", HTTP_GET, []() {
    int k = -1;
    for (int i = 0; i < NPOSES; i++) if (!used[i]) { k = i; break; }
    if (k >= 0) savePoseSlot(k);         // se a memoria estiver cheia, nao salva
    sendState();
  });
  server.on("/api/go", HTTP_GET, []() { player.stop(); goPose(server.arg("i").toInt()); sendState(); });
  server.on("/api/del", HTTP_GET, []() {
    int k = server.arg("i").toInt();
    if (k >= 0 && k < NPOSES) deletePoseSlot(k);
    sendState();
  });
  server.on("/api/play", HTTP_GET, []() {
    if (!engaged) engageAll();
    uint32_t dw = (uint32_t)server.arg("dwell").toInt();
    if (dw > 10000) dw = 10000;          // pausa maxima de 10 s entre poses
    player.start(server.arg("loop").toInt() == 1, dw);
    sendState();
  });
  server.onNotFound([]() { server.send(404, "text/plain", "nao encontrado"); });
}

// ========================================================================================
// SETUP: roda uma vez ao ligar
// ========================================================================================
void setup() {
  Serial.begin(115200);

  // Saidas do PCA9685 desligadas ate o usuario apertar "Ligar servos" ou mexer num slider.
  if (OE_PIN >= 0) { pinMode(OE_PIN, OUTPUT); digitalWrite(OE_PIN, HIGH); }

  // Procura o PCA9685 no I2C. Se nao achar, a pagina mostra um aviso.
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.beginTransmission(PCA_ADDR);
  pcaOk = (Wire.endTransmission() == 0);
  if (pcaOk) {
    pwm.begin();
    Wire.setClock(400000);                      // I2C rapido (400 kHz)
    pwm.setOscillatorFrequency(27000000);       // calibracao tipica do oscilador do PCA9685
    pwm.setPWMFreq(50);                         // servos usam 50 Hz (periodo de 20 ms)
    for (int i = 0; i < 16; i++) pwm.setPWM(i, 0, 4096);   // todos os canais desligados
  } else {
    Serial.println("PCA9685 NAO encontrado - confira SDA/SCL/alimentacao");
  }

  for (int i = 0; i < NJ; i++) J[i].init(CFG[i]);   // todas as juntas comecam no home
  prefs.begin("braco", false);
  loadPoses();

  // Rede Wi-Fi propria. O IP do ESP32 nessa rede e sempre 192.168.4.1
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  Serial.print("Wi-Fi: "); Serial.print(AP_SSID);
  Serial.print("  IP: "); Serial.println(WiFi.softAPIP());

  setupRoutes();
  server.begin();
  lastTick = millis();
}

// ========================================================================================
// LOOP: atende a pagina e, a cada 20 ms (50 Hz), avanca o movimento dos servos
// ========================================================================================
void loop() {
  server.handleClient();                         // responde aos pedidos do celular

  uint32_t now = millis();
  if (now - lastTick >= 20) {
    float dt = (now - lastTick) / 1000.0f;       // tempo desde o ultimo passo (s)
    lastTick = now;
    float scale = speedPct / 100.0f;
    bool all = true;                             // todos chegaram ao alvo?
    for (int i = 0; i < NJ; i++) {
      if (J[i].step(dt, scale) && pcaOk) writeJoint(i);   // so escreve se o angulo mudou
      if (J[i].on && !J[i].atTarget()) all = false;
    }
    // Sequencia de poses: o Player decide quando ir para a proxima pose.
    int g = player.update(now, all, used, NPOSES);
    if (g >= 0) goPose(g);
  }
}
```

### pagina.html (v1)
`braco_esp32/pagina.html`

```html
<!doctype html>
<!--
  Pagina de controle do braco, servida pelo proprio ESP32 em http://192.168.4.1

  O QUE ELA FAZ
  - Le do ESP32 a lista de juntas e seus limites (/api/state) e monta um slider por junta,
    com botoes de -1 / +1 grau para ajuste fino.
  - Ao arrastar um slider, envia o novo angulo (/api/move). Os envios passam por uma fila:
    so existe um pedido por vez e, enquanto um esta em andamento, fica guardado apenas o
    ultimo valor de cada slider. Assim o ESP32 nao fica sobrecarregado com centenas de pedidos.
  - Botoes: PARAR (congela onde esta), Ligar/Soltar servos, Posicao home.
  - Velocidade global (5 a 100 %).
  - Poses: salvar a posicao atual, ir para uma pose, apagar, e executar todas em sequencia
    (com pausa em ms e opcao de repetir).
  - A cada 0,7 s consulta o estado para manter a tela em dia (ex.: durante uma sequencia),
    e mostra "sem conexao" se o ESP32 parar de responder.
  - Tema claro/escuro automatico, feita para tela de celular. Nao usa nada da internet
    (funciona so com a rede do ESP32).

  Depois de editar este arquivo, gere de novo o pagina.h (ver instrucao dentro dele).
-->
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark"><meta name="theme-color" content="#0D2648">
<title>Braço ESP32</title>
<style>
:root{--bg:#0D2648;--card:#0D2A4F;--view:#0A1F3D;--ink:#FFFFFF;--dim:#E3E5E8;--mute:#88A5D6;--line:rgba(136,165,214,.22);--acc:#038FFD;--accink:#FFFFFF;--deep:#053A96;--ok:#4ADE80;--bad:#F0525E;--track:rgba(136,165,214,.28);--arm:#38A8FF;--ghost:rgba(136,165,214,.75);--grid:rgba(136,165,214,.13);--box:#88A5D6;--pt:#4ADE80;--mono:ui-monospace,'IBM Plex Mono',SFMono-Regular,Consolas,monospace}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.4 "Space Grotesk",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;padding:max(16px,env(safe-area-inset-top)) 16px 40px}
main{max-width:560px;margin:0 auto;display:grid;gap:14px}
header{display:flex;align-items:center;justify-content:space-between;gap:12px}
h1{font-size:20px;margin:0;font-weight:650;letter-spacing:-.01em}
.st{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--mute)}
.dot{width:10px;height:10px;border-radius:50%;background:var(--bad)}
.dot.on{background:var(--ok)}
.card{background:var(--card);border:1px solid var(--line);border-radius:3px;padding:14px}
.row{display:flex;gap:8px;flex-wrap:wrap}
button{font:inherit;font-weight:600;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:3px;padding:10px 14px;min-height:44px;cursor:pointer}
button:active{transform:translateY(1px)}
button.pri{background:var(--acc);border-color:var(--acc);color:var(--accink)}
button.stop{background:var(--bad);border-color:var(--bad);color:#fff;flex:1}
button.sm{min-height:36px;padding:4px 12px}
.row>button{flex:1}
.j{display:grid;gap:6px;padding:10px 0;border-top:1px solid var(--line)}
.j:first-child{border-top:0;padding-top:0}
.jh{display:flex;justify-content:space-between;align-items:baseline}
.jn{font-weight:600}
.jv{font-variant-numeric:tabular-nums;color:var(--mute)}
.jc{display:grid;grid-template-columns:44px 1fr 44px;gap:10px;align-items:center}
.jc button{padding:0;min-height:40px;font-size:20px}
input[type=range]{width:100%;height:40px;background:transparent;-webkit-appearance:none;appearance:none;touch-action:pan-y}
input[type=range]::-webkit-slider-runnable-track{height:6px;border-radius:3px;background:var(--track)}
input[type=range]::-moz-range-track{height:6px;border-radius:3px;background:var(--track)}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:28px;height:28px;border-radius:50%;background:var(--acc);margin-top:-11px;border:3px solid var(--card);box-shadow:0 0 0 1px var(--acc)}
input[type=range]::-moz-range-thumb{width:22px;height:22px;border-radius:50%;background:var(--acc);border:3px solid var(--card)}
input[type=range]:disabled{opacity:.45}
h2{font-size:13px;margin:0 0 10px;text-transform:uppercase;letter-spacing:.06em;color:var(--mute);font-weight:650}
.sp{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center}
.poses{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}
.pose{display:flex;border:1px solid var(--line);border-radius:3px;overflow:hidden}
.pose button{border:0;border-radius:0;min-height:40px}
.pose button+button{border-left:1px solid var(--line);color:var(--bad);padding:0 12px}
.pose.cur{outline:2px solid var(--acc)}
.pl{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-top:12px;color:var(--mute);font-size:14px}
.pl input[type=number]{width:84px;font:inherit;padding:8px;border-radius:3px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}
.pl label{display:flex;align-items:center;gap:6px}
.msg{min-height:20px;font-size:13px;color:var(--mute)}
.warn{display:none;color:var(--bad);font-size:13px}
/* tema SETA */
h1{letter-spacing:-.01em}
.brand{font:500 11px/1 var(--mono);color:var(--acc);letter-spacing:.12em;text-transform:uppercase;margin-bottom:4px}
h2,.vl,.st,.jv,.tcp,.steps,.msg{font-family:var(--mono)}
h2{color:var(--acc);letter-spacing:.1em;font-size:12px}
button{background:transparent}
button:hover{border-color:var(--acc)}
button.pri:hover{background:var(--deep)}
.card{background:var(--card)}
.tabs button.on,.steps button.on{box-shadow:0 0 0 1px var(--acc)}
input[type=text],input[type=number],select{background:var(--view)}
</style>
</head>
<body>
<main>
<header>
  <div><div class="brand">SETA · UFMT</div><h1>Braço ESP32</h1></div>
  <div class="st"><span id="dot" class="dot"></span><span id="stt">conectando…</span></div>
</header>

<div class="row">
  <button class="stop" id="bStop">PARAR</button>
</div>

<section class="card">
  <div class="row" style="margin-bottom:12px">
    <button id="bEng" class="pri">Ligar servos</button>
    <button id="bRelax">Soltar servos</button>
    <button id="bHome">Posição home</button>
  </div>
  <div class="warn" id="warn">PCA9685 não encontrado no I2C. Confira SDA/SCL e a alimentação.</div>
  <div id="joints"></div>
</section>

<section class="card">
  <h2>Velocidade</h2>
  <div class="sp"><span>Lento</span><input type="range" id="speed" min="5" max="100" step="1" value="40"><span id="spv">40%</span></div>
</section>

<section class="card">
  <h2>Poses salvas</h2>
  <div class="poses" id="poses"></div>
  <div class="row"><button id="bSave">+ Salvar pose atual</button></div>
  <div class="pl">
    <button class="pri sm" id="bPlay">▶ Executar</button>
    <button class="sm" id="bPStop">■ Parar</button>
    <label>Pausa <input type="number" id="dwell" min="0" max="10000" step="100" value="600"> ms</label>
    <label><input type="checkbox" id="loop"> repetir</label>
  </div>
</section>
<div class="msg" id="msg"></div>
</main>

<script>
// ---------- utilidades e comunicacao com o ESP32 ----------
const $=id=>document.getElementById(id);
let S=null, drag=-1, busy=false, queue={}, lastOk=0;
function msg(t){$('msg').textContent=t;clearTimeout(msg.t);msg.t=setTimeout(()=>$('msg').textContent='',3500)}
async function api(path){
  const r=await fetch('/api/'+path,{cache:'no-store'});
  if(!r.ok) throw new Error(r.status);
  lastOk=Date.now(); return r.json();
}
// Monta os sliders a partir da lista de juntas que o ESP32 informou.
function build(){
  const box=$('joints'); box.innerHTML='';
  S.j.forEach((j,i)=>{
    const d=document.createElement('div'); d.className='j';
    d.innerHTML=`<div class="jh"><span class="jn">${j.n}</span><span class="jv" id="v${i}">${Math.round(j.t)}°</span></div>
    <div class="jc"><button data-i="${i}" data-d="-1" aria-label="menos 1 grau">−</button>
    <input type="range" id="s${i}" min="${j.min}" max="${j.max}" step="1" value="${j.t}">
    <button data-i="${i}" data-d="1" aria-label="mais 1 grau">+</button></div>`;
    box.appendChild(d);
    const s=d.querySelector('input');
    s.addEventListener('input',()=>{drag=i;$('v'+i).textContent=s.value+'°';queue[i]=s.value;pump()});
    const end=()=>{setTimeout(()=>{if(drag===i)drag=-1},400)};
    s.addEventListener('change',end); s.addEventListener('pointerup',end);
  });
  box.querySelectorAll('button[data-d]').forEach(b=>b.addEventListener('click',()=>{
    const i=+b.dataset.i, s=$('s'+i); let v=Math.max(+s.min,Math.min(+s.max,+s.value+(+b.dataset.d)));
    s.value=v;$('v'+i).textContent=v+'°';queue[i]=v;pump();
  }));
}
// Fila de envio: manda so o valor mais recente de cada slider, um pedido por vez.
async function pump(){
  if(busy) return; busy=true;
  try{
    while(Object.keys(queue).length){
      const q=queue; queue={};
      const p=Object.entries(q).map(([i,a])=>`j${i}=${a}`).join('&');
      S=await api('move?'+p); render(true);
      await new Promise(r=>setTimeout(r,30));
    }
  }catch(e){status(false)}
  busy=false;
}
function status(ok){
  $('dot').className='dot'+(ok?' on':''); $('stt').textContent=ok?(S&&S.engaged?'servos ligados':'servos soltos'):'sem conexão';
}
// Atualiza a tela com o estado recebido (sem mexer no slider que o usuario esta arrastando).
function render(keep){
  if(!S) return;
  status(true);
  $('warn').style.display=S.pca?'none':'block';
  $('spv').textContent=S.speed+'%'; if(document.activeElement!==$('speed')) $('speed').value=S.speed;
  S.j.forEach((j,i)=>{
    if(drag===i||queue[i]!==undefined) return;
    const s=$('s'+i); if(s){s.value=j.t;$('v'+i).textContent=Math.round(j.t)+'°'}
  });
  $('bEng').textContent=S.engaged?'Servos ligados ✓':'Ligar servos';
  const pz=$('poses'); pz.innerHTML='';
  S.poses.forEach(i=>{
    const e=document.createElement('div'); e.className='pose'+(S.playing&&S.cur===i?' cur':'');
    e.innerHTML=`<button data-go="${i}">Pose ${i+1}</button><button data-del="${i}" aria-label="apagar">×</button>`;
    pz.appendChild(e);
  });
  if(!S.poses.length) pz.innerHTML='<span style="color:var(--mute);font-size:14px">Nenhuma pose salva ainda.</span>';
}
// Consulta periodica do estado.
async function poll(){
  try{ if(!busy){const d=await api('state'); if(!S||!S.j||S.j.length!==d.j.length){S=d;build()}else S=d; render(); } }
  catch(e){status(false)}
}
async function act(path,okmsg){
  try{S=await api(path);render();if(okmsg)msg(okmsg)}catch(e){status(false);msg('Falha de comunicação')}
}
// ---------- botoes ----------
$('bStop').onclick=()=>act('stop');
$('bEng').onclick=()=>act('engage');
$('bRelax').onclick=()=>act('relax','Servos soltos (sem torque)');
$('bHome').onclick=()=>act('home');
$('bSave').onclick=()=>act('save','Pose salva');
$('bPlay').onclick=()=>act('play?loop='+($('loop').checked?1:0)+'&dwell='+(+$('dwell').value||0));
$('bPStop').onclick=()=>act('stop');
$('poses').addEventListener('click',e=>{
  const g=e.target.closest('[data-go]'),d=e.target.closest('[data-del]');
  if(g) act('go?i='+g.dataset.go); else if(d) act('del?i='+d.dataset.del,'Pose apagada');
});
let sp=null;
$('speed').addEventListener('input',()=>{$('spv').textContent=$('speed').value+'%';clearTimeout(sp);sp=setTimeout(()=>act('speed?v='+$('speed').value),120)});
poll(); setInterval(poll,700);
setInterval(()=>{if(Date.now()-lastOk>2500)status(false)},1000);
</script>
</body>
</html>
```
