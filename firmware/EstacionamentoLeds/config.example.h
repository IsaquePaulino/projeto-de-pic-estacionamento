#pragma once

// Copie para config.local.h nesta pasta. Nao compartilhe as credenciais.
#define WIFI_SSID ""
#define WIFI_PASSWORD ""

// Mantenha em simulacao ate confirmar fita, alimentacao e pino do ESP8266.
#define LED_SIMULATION 1
#define LED_DATA_GPIO (-1)  // Numero GPIO real, nao o numero escrito como D na placa.
#define LED_COUNT 20       // Quantidade fisica de pixels; ajustar para sua fita.
#define LED_BRIGHTNESS 32
#define LED_COMMAND_TIMEOUT_MS 5000
#define LED_HTTP_PORT 80

// WS2812B normalmente usa GRB/800 kHz. Confirmar o modelo antes de ativar.
#define LED_PIXEL_TYPE (NEO_GRB + NEO_KHZ800)
