# Fita de LEDs no NodeMCU 1.0 (ESP8266)

A ESP32-CAM continua capturando imagens. O computador detecta a ocupação e envia
os estados ao NodeMCU por HTTP/Wi-Fi. O USB do NodeMCU serve para upload e serial;
esta implementação não envia os estados pela porta COM.

## Associação confirmada pelo usuário

| Vaga | LED físico, contando a partir de 1 | led_index no JSON, a partir de 0 |
| --- | --- | --- |
| V01 | 1 | 0 |
| V02 | 3 | 2 |
| V03 | 5 | 4 |
| V04 | 7 | 6 |
| V05 | 9 | 8 |
| V06 | 11 | 10 |
| V07 | 13 | 12 |
| V08 | 15 | 14 |
| V09 | 17 | 16 |
| V10 | 19 | 18 |

O cadastro fica em config/parking.json e não altera ROIs nem posições do mapa.
Após cada comando completo, pixels sem vaga associada ficam apagados. São
necessários pelo menos 19 pixels. Configure LED_COUNT para a quantidade real da
fita; o arquivo local preparado usa 20 como valor inicial.

Cores configuradas em config/system.json: free=[0,255,0] (verde),
occupied=[255,0,0] (vermelho), unknown=[255,255,0] (amarelo).

## Hardware e preparação

O usuário confirmou NodeMCU 1.0 e sinal de dados no **D2**, que corresponde ao
**GPIO4**. O sketch foi preparado para a fita WS2812B prevista no projeto,
com ordem GRB e sinal de 800 kHz. Se sua fita for de outro tipo, confirme o modelo
antes de ativar o controle físico; fitas RGB analógicas não usam este protocolo.

Use alimentação adequada à tensão e à quantidade de pixels da fita, terra comum
com o NodeMCU e sinal entrando no DIN. Não alimente a fita pelo pino 3V3.
Na montagem confirmada pelo usuário, o 5V e o GND vêm de uma USB-TTL conectada
ao computador; a câmera e o NodeMCU têm seus próprios cabos USB. O desenho e os
limites dessa alimentação estão em [esquematico.md](esquematico.md).
As orientações de fonte, conversão de nível e resistor estão em
[hardware.md](hardware.md). Ligação, corrente e funcionamento físico não foram
validados pelo agente.

## Arduino IDE: sketch separado

1. Em Arquivo > Preferências, acrescente a URL do pacote ESP8266, preservando a
   URL ESP32 que já estiver cadastrada:

   ```text
   https://arduino.esp8266.com/stable/package_esp8266com_index.json
   ```

2. No Gerenciador de Placas, instale **esp8266 by ESP8266 Community 3.1.2**.
3. No Gerenciador de Bibliotecas, instale **Adafruit NeoPixel** (1.15.5 usada
   nesta preparação) e **ArduinoJson 7.4.2**.
4. Abra **firmware/EstacionamentoLeds/EstacionamentoLeds.ino**.
5. Selecione **NodeMCU 1.0 (ESP-12E Module)** e a porta do NodeMCU. A porta pode
   mudar ao trocar de entrada USB; não confunda com a da ESP32-CAM.

Ao preparar em outro computador, copie config.example.h para config.local.h na
pasta desse sketch. Preencha o Wi-Fi de 2,4 GHz e o pino/quantidade confirmados.
O exemplo público usa LED_SIMULATION=1 e GPIO=-1 como padrão. Para hardware, o
arquivo local deve conter LED_SIMULATION=0 e LED_DATA_GPIO=4. Não editar o
config.local.h da câmera para isso.

Nesta instalação, o arquivo local do NodeMCU foi preparado com o mesmo Wi-Fi da
câmera, GPIO4/D2 e modo hardware. Ele é ignorado pelo Git. A rede precisa permitir
comunicação entre o computador, a câmera e o NodeMCU.

Clique em Verificar e depois faça Carregar manualmente. Esse upload substitui o
programa anterior do NodeMCU. Não grave o sketch de LEDs na ESP32-CAM.
Abra o Monitor Serial em 115200 e anote o endereço após `Controlador: http://...`.

## Ativar no computador

No .env da raiz, preserve ESP32_BASE_URL com o endereço da câmera e acrescente:

```dotenv
LED_MODE=hardware
LED_BASE_URL=http://192.168.1.60
```

O endereço acima é ilustrativo: substitua pelo IP do **NodeMCU**, sem /leds.
Reinicie o servidor após editar .env. Não há ativação automática: enquanto o IP
do controlador não estiver configurado, mantenha LED_MODE=simulation.

O painel mostra `ESP8266 · Comandos confirmados` quando o firmware confirma o
recebimento. Isso não comprova que a fita física está ligada ou exibindo a cor.
Falhas aparecem separadamente dos estados da câmera, sem marcar vagas livres.
Em /api/status, led_transport informa conexão, erro e última confirmação.

## Protocolo e falhas

POST /leds recebe a lista completa de LEDs associados, com índices únicos dentro
do limite físico, estado canônico e três canais RGB inteiros entre 0 e 255:

```json
{"schema_version":1,"leds":[{"index":0,"state":"free","rgb":[0,255,0]}]}
```

GET /health informa modo de simulação, LED_COUNT, watchdog e estado de segurança.
O backend envia nas mudanças e como heartbeat a cada 2 segundos, com timeout de
rede de 1 segundo. O envio não bloqueia a aquisição do vídeo e reconecta nas
tentativas seguintes. Um comando recusado não é relatado como aplicado.

O firmware valida o pacote inteiro antes de aplicar as cores. Índices repetidos,
fora de LED_COUNT, estados inválidos ou RGB inválido resultam em HTTP 400 e não
renovam o watchdog. O backend detecta confirmação em modo de simulação como erro
quando se espera hardware.

Ao ligar, o firmware inicia todos os pixels configurados em amarelo enquanto
ainda não conhece o cadastro. Após o primeiro pacote, apenas os associados
participam do watchdog, e os demais ficam apagados. Sem comandos válidos por
5 segundos, ou ao detectar perda de Wi-Fi, os associados voltam a amarelo.
Se a câmera parar, o backend envia unknown no heartbeat seguinte; encerramento
do computador também é coberto pelo watchdog. Não há detecção de fio solto ou
falha elétrica da fita.

## Ensaio físico pendente

Calibre as vagas e capture referência vazia no painel. Confirme LED1 verde para
V01 livre; coloque um carro e confira vermelho; interrompa a câmera e confira
amarelo. Repita nas dez vagas, conferindo que os LEDs pares ficam apagados.
Encerre o backend e verifique o watchdog após 5 segundos. Observe interferência
da luz da fita na imagem e ajuste a posição da fita fora das ROIs.

Testes automatizados usam transporte HTTP simulado; não comprovam cores ou
ligações reais. O agente não fez upload de firmware nem ensaio físico da fita.

## Referências

- [Pinos oficiais do NodeMCU no core 3.1.2](https://github.com/esp8266/Arduino/blob/3.1.2/variants/nodemcu/pins_arduino.h)
- [ESP8266WiFi](https://arduino-esp8266.readthedocs.io/en/latest/esp8266wifi/readme.html)
- [Adafruit NeoPixel](https://github.com/adafruit/Adafruit_NeoPixel)
- [ArduinoJson 7](https://arduinojson.org/v7/api/json/deserializejson/)
