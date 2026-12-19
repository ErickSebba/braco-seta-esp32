# Braço DIY com ESP32 — base nova + controle por celular

## O que tem aqui
- `base_3d/` — caixa e tampa novas (STEP + STL), nas **mesmas coordenadas do modelo original**, então encaixam direto na montagem. `gerar_base.py` gera tudo de novo (precisa de `pip install cadquery`); as medidas dos módulos estão no topo do arquivo.
- `firmware/braco_esp32/` — sketch do ESP32 (`braco_esp32.ino`), com a página do app embutida (`pagina.h`, gerada de `pagina.html`).
- `imagens/` — renders de conferência.

## Base nova
Substitui a base cilíndrica e os 4 pés em X. O Uno sai do modelo.
- Caixa 154 × 112 × 52,5 mm (tampa de 3,5 mm), mesma altura total da original, então a mesa giratória assenta no mesmo nível.
- Dentro: servo MG996R da cintura preso por 2 nervuras (apoio das abas), bolsos para **ESP32** (57×29,5), **conversor** (67×31) e **PCA9685** (64×27).
- Parede de trás (lado oposto ao da garra): abertura do **USB** do ESP32, furo de **Ø11** para jack DC 5,5×2,1 e recorte de **21×15,2** para chave tipo KCD1. A chave e o jack ficam do lado de fora.
- Ventilação ao lado do conversor, rasgo na tampa para o chicote dos servos (fora do raio da mesa giratória) e 4 orelhas de fixação com furo Ø5,5.
- Parafusos: 6× M3 para a tampa (furo-guia de 2,6 mm nos pinos, serve rosca direta no plástico ou inserto) e 4× M3 com arruela nas abas do servo.
- Impressão: caixa com a abertura para cima, tampa deitada. PETG, 3–4 perímetros, 20–25% de preenchimento. Cabe em mesa de 180×180.

Medidas dos módulos são padrão de mercado + 1 mm de folga. Se o seu conversor, ESP32 ou PCA9685 for maior, é só mudar `ESP32`, `PCA` e `BUCK` no `gerar_base.py` e rodar de novo.

## Ligação
| De | Para |
|---|---|
| ESP32 GPIO21 | PCA9685 SDA |
| ESP32 GPIO22 | PCA9685 SCL |
| ESP32 3V3 | PCA9685 VCC (lógica) |
| ESP32 GPIO4 (opcional) | PCA9685 OE |
| ESP32 GND, PCA9685 GND, GND do conversor | **todos juntos** |
| Conversor (saída 6,0 V) | PCA9685 V+ (borne verde) e ESP32 VIN |
| Jack DC → chave → conversor (entrada) | fonte de 7–12 V |

Servos nos canais do PCA9685: 0 Base, 1 Ombro, 2 Cotovelo, 3 Punho, 4 Giro do punho, 5 Garra.

**Energia (importante)**
- Regule o conversor para **6,0 V antes** de ligar os servos. Use um de **pelo menos 5 A**; três MG996R juntos puxam bastante em esforço.
- Ponha um capacitor de 470–1000 µF perto do V+ do PCA9685.
- Desligue a chave antes de plugar o USB do computador para gravar (evita alimentar o ESP32 por dois lados).

## Firmware
1. Arduino IDE → instale o pacote **esp32 (Espressif)** e a biblioteca **Adafruit PWM Servo Driver**.
2. Abra `braco_esp32.ino`, placa **ESP32 Dev Module**, e grave.
3. No celular, conecte na rede **BracoESP32** (senha `braco1234`) e abra **http://192.168.4.1**.

No app: um slider por junta (com botões ±1°), **PARAR**, **Soltar servos** (tira o torque), **Posição home**, controle de velocidade, e até 10 poses salvas que ficam na memória do ESP32, com execução em sequência (pausa e repetição).

**Antes de ligar os servos pela primeira vez**, deixe o braço na posição de repouso (90° em tudo, garra semiaberta): o firmware assume que ele começa no home. Depois ajuste na tabela `CFG` do `.ino` os limites mínimo/máximo de cada junta conforme o curso real do braço (os valores atuais são conservadores, não medidos). Se um servo vibrar nos extremos, reduza o intervalo de pulso (500–2500 µs).

## O que foi e o que não foi testado
- Testado: lógica de movimento e sequência de poses (no PC), página do app no navegador contra uma API simulada, sintaxe do sketch.
- **Não testado**: compilação com o pacote real do ESP32 e o braço funcionando. Se o compilador reclamar de algo, me mande a mensagem.
- Base: conferi no CAD que servo e módulos não encostam nas paredes e que as peças fecham como sólidos. Não imprimi.
- Como a base é maior que a original (84 mm à frente do eixo), a garra não chega tão baixo perto da base. E o apoio é menor que os pés em X: aparafuse as orelhas numa tábua ou use grampo quando o braço estiver esticado.
