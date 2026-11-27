# Esquemático do projeto

![Esquemático de alimentação e comunicação](esquematico.svg)

[Abrir o desenho vetorial em tamanho completo](esquematico.svg).

## Componentes e suas funções

| Componente | Função | Alimentação na montagem relatada |
| --- | --- | --- |
| Computador | Processamento OpenCV, API, painel e envio dos estados | Alimenta os dispositivos pelas portas USB |
| ESP32-CAM | Captura e entrega imagens JPEG | Seu próprio USB/base USB conectado ao computador |
| NodeMCU 1.0 / ESP8266 | Recebe os estados e controla os pixels da fita | Cabo USB próprio conectado ao computador |
| USB-TTL | Ponto de alimentação de 5V para a fita | Outra porta USB do computador |
| Fita RGB endereçável | Indica livre, ocupada e desconhecida | 5V e GND da USB-TTL |

A USB-TTL não faz o controle das cores. Os comandos chegam ao ESP8266 por
Wi-Fi/HTTP; o ESP8266 gera o sinal dos LEDs pelo D2. TX e RX da USB-TTL não
participam desse controle na montagem descrita. A ESP32-CAM não usa essa
USB-TTL para sua alimentação ou programação: tem sua conexão USB própria.

## Ligações confirmadas pelo usuário

| Origem | Destino | Tipo |
| --- | --- | --- |
| USB do computador | USB próprio da ESP32-CAM/base | Alimentação e programação |
| Outra USB do computador | USB do NodeMCU | Alimentação e programação |
| Outra USB do computador | USB da USB-TTL | Alimentação do adaptador |
| Pino 5V da USB-TTL | 5V da fita | Alimentação |
| GND da USB-TTL | GND da fita | Retorno de alimentação |
| D2 / GPIO4 do NodeMCU | DIN da fita | Dados dos pixels |

NodeMCU, USB-TTL e fita precisam ter GND comum. O desenho representa a referência
elétrica compartilhada, sem afirmar a existência de um jumper adicional não
informado. DIN é a entrada da cadeia; respeite as setas da fita.

## Comunicação e processamento

```mermaid
flowchart LR
    CAM[ESP32-CAM] -->|JPEG por HTTP| PC[Computador: OpenCV e FastAPI]
    PC -->|Estados por HTTP e heartbeat| NODE[NodeMCU ESP8266]
    NODE -->|D2 / GPIO4 para DIN| FITA[Fita RGB endereçável]
    PC -->|API local| UI[Tela de vagas no monitor]
```

As duas placas e o computador precisam comunicar pela mesma rede local.
Os cabos USB alimentam e permitem programar as placas; a aplicação não envia os
estados dos LEDs pela porta serial. Não há fio de dados entre os dois ESPs.

## Correspondência das vagas

O primeiro pixel físico representa V01; o segundo fica apagado; o terceiro
representa V02. A sequência segue até V10 no pixel 19. No arquivo de configuração,
os índices começam em zero: 0, 2, 4, ..., 18. As cores são verde para livre,
vermelho para ocupada e amarelo para desconhecida. Consulte a
[tabela completa](leds-esp8266.md#associação-confirmada-pelo-usuário).

## Alimentação e limites do desenho

O desenho documenta a montagem confirmada pelo usuário, sem dimensionar a corrente
da porta USB, das trilhas ou do pino 5V da USB-TTL. Esse limite depende do modelo
do adaptador e do computador. A USB-TTL não deve ser tratada como uma fonte de
corrente ilimitada; ampliar a fita exige conferir o consumo e a alimentação.
Não usar a saída 3V3 nem os pinos TX/RX como alimentação da fita.

O firmware mantém brilho inicial 32/255; isso não substitui o dimensionamento
elétrico. O modelo exato e a quantidade total de pixels da fita não foram
informados. O código está preparado para pixels compatíveis com WS2812B,
GRB/800 kHz, e o arquivo local inicial usa 20 pixels. Uma fita RGB analógica
não é compatível com esse sinal.

Resistor de dados, capacitor e conversão de nível lógico são descritos em
[hardware.md](hardware.md), a partir das
[boas práticas da Adafruit](https://learn.adafruit.com/adafruit-neopixel-uberguide/best-practices).
Não foram relatados como componentes já instalados e, por isso, não aparecem
como parte da montagem no desenho. A capacidade de alimentação deve ser
conferida pelas especificações do conjunto, conforme o
[guia de alimentação dos pixels](https://learn.adafruit.com/adafruit-neopixel-uberguide/powering-neopixels).
