# Projeto de PIC Estacionamento

Monitoramento de vagas de uma maquete com **ESP32-CAM, NodeMCU ESP8266 e fita RGB
endereçável**. O computador recebe as imagens, identifica ocupação com OpenCV
tradicional e mostra as vagas em um painel que pode ficar em tela cheia.

O projeto começa com 10 vagas e permite ampliar o cadastro por configuração.
Toda a operação acontece na rede local, sem IA, modelos treinados ou serviços
pagos. O computador precisa continuar ligado e executando o programa.

## Como o projeto funciona

1. A **ESP32-CAM** captura imagens JPEG e as disponibiliza por HTTP.
2. O **computador** compara cada região de vaga com uma referência vazia,
   filtra ruído e confirma mudanças de estado.
3. O **ESP8266** recebe os estados do computador por Wi-Fi e controla a fita.
4. O **monitor** mostra vagas livres, ocupadas e desconhecidas em tempo real.

| Estado | Cor na fita e no painel | Significado |
| --- | --- | --- |
| `free` | Verde | Vaga confirmada como livre |
| `occupied` | Vermelho | Vaga confirmada como ocupada |
| `unknown` | Amarelo | Leitura indisponível ou ainda sem confirmação |

O sistema identifica **ocupação**, sem classificar o objeto como carro. Uma mão
ou outro objeto na região também pode mudar a leitura. Falta de imagem ou
referência nunca é interpretada como vaga livre.

## Esquemático e montagem

![Esquemático do Projeto de PIC Estacionamento](docs/esquematico.svg)

[Abrir o esquemático completo e a tabela de ligações](docs/esquematico.md).

Na montagem informada, todos os dispositivos são alimentados pelo computador:

| Componente | Conexão USB e função |
| --- | --- |
| ESP32-CAM | Usa seu próprio USB/base USB; captura as imagens |
| NodeMCU 1.0 / ESP8266 | Usa outro cabo USB; controla a fita pelo **D2/GPIO4** |
| USB-TTL | Usa outra USB; fornece **5V e GND à fita** |
| Fita RGB endereçável | Recebe alimentação da USB-TTL e dados DIN do ESP8266 |

A **USB-TTL não controla as cores**: o fio DIN vem do D2 do NodeMCU. TX e RX da
USB-TTL não são usados para controlar a fita. NodeMCU, USB-TTL e fita precisam
compartilhar GND. Não há fio de dados entre os dois ESPs; as mensagens do projeto
trafegam por Wi-Fi/HTTP.

A ligação de alimentação relatada não é um dimensionamento de corrente da USB-TTL
ou da porta USB. Confira os limites do adaptador e da fita antes de ampliar a
montagem. Não use 3V3 ou TX/RX para alimentar a fita. Detalhes e referências em
[hardware](docs/hardware.md) e [esquemático](docs/esquematico.md).

## Vagas e LEDs

Usamos um pixel por vaga e deixamos um pixel apagado entre as vagas:

| Vaga | LED físico | Índice no arquivo |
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

A associação fica em `config/parking.json`; índices começam em zero.
Depois de receber o cadastro, o firmware apaga os pixels não associados.
São necessários pelo menos 19 pixels. Ajuste `LED_COUNT` à quantidade real
da fita; a configuração inicial do sketch usa 20.

## Instalação em outro computador

### 1. Requisitos

- Windows com PowerShell e **Python 3.12**.
- Arduino IDE 2.x.
- ESP32-CAM AI Thinker com OV2640 e sua interface/base USB.
- NodeMCU 1.0 (ESP-12E Module).
- Fita RGB endereçável compatível com **WS2812B, GRB/800 kHz**.
- USB-TTL e cabos USB de dados para a montagem descrita.
- Rede Wi-Fi **2,4 GHz**, acessível pelas duas placas e pelo computador.
- Internet para baixar os pacotes na preparação inicial.

O modelo exato da fita não foi informado; o firmware está configurado para o
protocolo acima. Fitas RGB analógicas não são compatíveis com esse sketch.

Baixe o ZIP do repositório e extraia ou use:

```powershell
git clone https://github.com/IsaquePaulino/projeto-de-pic-estacionamento.git
Set-Location .\projeto-de-pic-estacionamento
```

Todos os comandos seguintes partem da **raiz**, onde está este README.

### 2. Instalar os pacotes da Arduino IDE

Em **Arquivo > Preferências > URLs adicionais para Gerenciadores de Placas**,
adicione as duas URLs, preservando outras que já estiverem cadastradas:

```text
https://espressif.github.io/arduino-esp32/package_esp32_index.json
https://arduino.esp8266.com/stable/package_esp8266com_index.json
```

Instale pelo Gerenciador de Placas:

| Pacote | Versão usada | Placa a selecionar |
| --- | --- | --- |
| esp32 by Espressif Systems | 2.0.17 | AI Thinker ESP32-CAM |
| esp8266 by ESP8266 Community | 3.1.2 | NodeMCU 1.0 (ESP-12E Module) |

Pelo Gerenciador de Bibliotecas, instale **Adafruit NeoPixel 1.15.5** e
**ArduinoJson 7.4.2**, usadas pelo sketch dos LEDs. A câmera não precisa
dessas bibliotecas. Se as placas não aparecerem, reabra a IDE após a instalação.

### 3. Configurar o Wi-Fi de cada placa

Crie um `config.local.h` **em cada pasta de sketch**, copiando o respectivo
`config.example.h`. O nome não pode terminar em `.txt`.

- `firmware/EstacionamentoCam/config.local.h`
- `firmware/EstacionamentoLeds/config.local.h`

Em ambos os arquivos locais, preencha a rede:

```cpp
#define WIFI_SSID "NOME_DA_SUA_REDE"
#define WIFI_PASSWORD "SUA_SENHA"
```

Use 2,4 GHz e uma rede que permita comunicação entre dispositivos. O computador
pode usar 5 GHz se o roteador permitir acesso aos dispositivos de 2,4 GHz.
As senhas devem ficar somente nos arquivos locais, ignorados pelo Git.

No arquivo local **dos LEDs**, após conferir o hardware, configure:

```cpp
#define LED_SIMULATION 0
#define LED_DATA_GPIO 4  // D2 do NodeMCU
#define LED_COUNT 20     // Substitua pela quantidade real da fita
#define LED_BRIGHTNESS 32
#define LED_COMMAND_TIMEOUT_MS 5000
```

O exemplo público permanece em simulação, com GPIO=-1. Para testar sem fita,
mantenha `LED_SIMULATION=1` e o backend em `LED_MODE=simulation`.

### 4. Gravar os dois sketches, um por vez

| Dispositivo | Arquivo a abrir na Arduino IDE | Configuração |
| --- | --- | --- |
| ESP32-CAM | `firmware/EstacionamentoCam/EstacionamentoCam.ino` | AI Thinker ESP32-CAM; DIO; 40 MHz; Huge APP |
| ESP8266 | `firmware/EstacionamentoLeds/EstacionamentoLeds.ino` | NodeMCU 1.0 (ESP-12E Module) |

Mantenha os arquivos `.cpp` e `.h` nas respectivas pastas. Não copie apenas o
conteúdo do `.ino` para um sketch vazio.

Selecione a porta COM da placa correta, clique em **Verificar (✓)** e depois em
**Carregar (→)**. Para identificar a porta, desconecte só a placa desejada e
confira qual porta desaparece; reconecte e selecione a que reaparecer.
Não use a seleção de placa da câmera para gravar o ESP8266.

Feche o Monitor Serial durante o upload. Depois, abra em **115200 baud**.
Pressione RST se necessário e anote os endereços informados:

- Câmera: `Captura: http://IP_DA_CAMERA:80/capture`.
- NodeMCU: `Controlador: http://IP_DOS_LEDS`.

A sequência de gravação da câmera depende da base/programador; detalhes em
[Arduino IDE](docs/arduino-ide.md) e [teste da câmera](docs/camera.md).
O guia do NodeMCU está em [LEDs no ESP8266](docs/leds-esp8266.md).

### 5. Preparar Python e o arquivo .env

No PowerShell, na raiz:

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ./backend
.\.venv\Scripts\python.exe -m pip check
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

No `.env`, use os IPs atuais das duas placas. Exemplo ilustrativo para hardware:

```dotenv
ESP32_BASE_URL=http://192.168.1.50
LED_MODE=hardware
LED_BASE_URL=http://192.168.1.60
```

Use somente host e porta: **sem `/capture` ou `/leds` no final**.
Não use os IPs de outro computador ou os exemplos sem substituir pelos reais.
Se o roteador mudar os IPs, atualize `.env` e reinicie o servidor.
O modo padrão do projeto é `LED_MODE=simulation`.

A instalação já inclui `opencv-python-headless`. Não instale também
`opencv-python` no mesmo ambiente. Não precisa ativar a `.venv`, alterar a
política de execução do PowerShell, instalar Node.js ou usar npm.

### 6. Rodar o painel

```powershell
.\iniciar-monitor.bat
```

| Tela | Endereço no computador |
| --- | --- |
| Calibração, câmera e ajustes | **http://127.0.0.1:8000/** |
| Exibição das vagas no monitor | **http://127.0.0.1:8000/monitor** |

O mesmo processo serve frontend e backend. Não abra `frontend/index.html` pelo
Explorador nem use Live Server. A foto individual continua no `/capture` da placa;
o vídeo contínuo fica no painel do computador.

Arraste a tela de vagas para o monitor desejado e pressione **F11**, ou use
o botão de tela cheia. Mantenha o servidor e o navegador abertos.
Para encerrar, pressione **Ctrl+C** no terminal. Execute só uma instância.

### 7. Calibrar e testar

1. Fixe a câmera e escolha uma vaga no painel de configuração.
2. Clique em **Selecionar região na imagem**, marque os quatro cantos distintos
   e clique em **Salvar região**.
3. Repita nas vagas desejadas. Se recebeu configurações de outra maquete,
   refaça as regiões antes de iniciar.
4. Retire os carros das regiões calibradas, marque a confirmação e clique em
   **Capturar referência vazia**.
5. Clique em **Iniciar análise**. Coloque e retire os carros para conferir
   a tela e os pixels associados.

Vagas sem região ficam desconhecidas. Alterar a calibração, mudar a câmera
ou o endereço usado na referência pode exigir nova referência.
Não capture a referência com carros estacionados.
Roteiro completo em [teste de ocupação](docs/teste-ocupacao.md).

## Falhas e estado desconhecido

O backend envia os estados nas mudanças e como heartbeat. O envio dos LEDs tem
uma thread própria, para que falhas no controlador não bloqueiem o vídeo.

O NodeMCU usa um watchdog de **5 segundos**: sem comandos válidos, os pixels
associados ficam amarelos. Ao ligar, antes de conhecer as associações, todos os
pixels configurados começam amarelos. Depois do primeiro pacote, os pixels
intermediários ficam apagados. O painel diferencia conexão da câmera e dos LEDs.

Sem imagem recente, referência válida ou análise ativa, o sistema não indica
vaga livre. A tela de monitor também descarta a indicação de disponibilidade
ao perder a conexão. Confirmação HTTP do NodeMCU não comprova a luz física da fita.

## Problemas comuns

| Sintoma | O que conferir |
| --- | --- |
| NodeMCU não aparece na lista | Instale o pacote ESP8266 e reabra a Arduino IDE |
| Upload identifica outro chip | Confira placa selecionada e porta da placa correta |
| Porta não existe ou acesso negado | Confira cabo de dados, reconexão e outros monitores seriais |
| Upload fica em Connecting | Verifique o modo de gravação da sua base e a conexão USB |
| Câmera ou LEDs não respondem | Confira rede local, IPs atuais e isolamento entre dispositivos |
| Todos os LEDs amarelos | Confira Wi-Fi, `LED_MODE`, `LED_BASE_URL`, referência e análise no painel |
| Cores trocadas na fita | Confira modelo, ordem RGB/GRB e `LED_PIXEL_TYPE` |
| Vaga fica desconhecida | Confira ROI, referência, imagem atual e mensagens do painel |
| Dados antigos no navegador | Atualize com Ctrl+F5 |
| Porta 8000 ocupada | Feche o servidor anterior antes de iniciar outro |

## Organização do repositório

| Caminho | Conteúdo |
| --- | --- |
| `firmware/EstacionamentoCam/` | Sketch e módulos da câmera |
| `firmware/EstacionamentoLeds/` | Sketch do NodeMCU para a fita |
| `backend/src/parking_monitor/` | Aquisição, detector, estados, API e transporte de LEDs |
| `frontend/` | Calibração e tela para o monitor |
| `config/` | Vagas, coordenadas do mapa, ROIs, LEDs e parâmetros |
| `docs/` | Esquemático e guias técnicos |
| `tests/` | Testes automatizados e ensaios de navegador |
| `data/` | Referências, capturas e builds locais, ignorados pelo Git |

As coordenadas das regiões na câmera são independentes do mapa visual.
A quantidade de vagas e a associação dos LEDs vêm dos arquivos de configuração.

## Verificação e limitações

Para instalar as ferramentas de teste e executar:

```powershell
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
.\.venv\Scripts\python.exe -m pytest tests -q
```

Os ensaios de navegador são opcionais, requerem Chrome e o extra `ui`:

```powershell
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev,ui]"
.\.venv\Scripts\python.exe tests/ui_smoke.py
.\.venv\Scripts\python.exe tests/display_smoke.py
```

Os testes usam cenas e/ou transporte HTTP sintéticos e não comprovam precisão
com os carros da maquete. A câmera teve captura confirmada e o NodeMCU confirmou
recebimento dos estados; desempenho físico, corrente da montagem e precisão do
detector não foram medidos pelo agente. Sombras, reflexos, mudança de enquadramento
e objetos parecidos com o piso ainda podem causar erros.

## Compartilhar e contribuir

Não publique `.env`, `config.local.h`, senhas, capturas reais, referências vazias,
`.venv` ou builds. O `.gitignore` protege o fluxo normal do Git, mas não filtra
um ZIP criado manualmente pelo Explorador de Arquivos.

Use os arquivos de exemplo para preparar outra instalação. As orientações para
contribuições estão em [AGENTS.md](AGENTS.md). PlatformIO fica apenas como
compatibilidade; o fluxo principal de firmware é a Arduino IDE.

- [Esquemático e ligações](docs/esquematico.md)
- [LEDs no NodeMCU](docs/leds-esp8266.md)
- [Vídeo e teste de ocupação](docs/teste-ocupacao.md)
- [Arduino IDE](docs/arduino-ide.md)
- [Arquitetura](docs/arquitetura.md)
- [Configuração](docs/configuracao.md)
- [Hardware](docs/hardware.md)
- [Etapas e validações](docs/etapas.md)
