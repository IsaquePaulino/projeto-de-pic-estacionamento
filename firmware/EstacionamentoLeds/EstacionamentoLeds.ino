// Controlador independente ESP8266. Nao gravar este sketch na ESP32-CAM.
#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include <Adafruit_NeoPixel.h>
#include <ArduinoJson.h>

#if __has_include("config.local.h")
#include "config.local.h"
#else
#include "config.example.h"
#endif

static_assert(LED_COUNT > 0 && LED_COUNT <= 300, "LED_COUNT deve estar entre 1 e 300.");
static_assert(LED_BRIGHTNESS >= 0 && LED_BRIGHTNESS <= 255, "Brilho invalido.");
static_assert(LED_COMMAND_TIMEOUT_MS >= 3000, "Timeout deve ser pelo menos 3000 ms.");
static_assert(LED_SIMULATION == 0 || LED_SIMULATION == 1, "Modo invalido.");
#if !LED_SIMULATION
static_assert(LED_DATA_GPIO >= 0 && LED_DATA_GPIO <= 15 &&
              !(LED_DATA_GPIO >= 6 && LED_DATA_GPIO <= 11) &&
              LED_DATA_GPIO != 1 && LED_DATA_GPIO != 3,
              "Confirme o GPIO da fita; nao usar flash ou UART.");
#endif

Adafruit_NeoPixel pixels(LED_COUNT, LED_DATA_GPIO, LED_PIXEL_TYPE);
ESP8266WebServer server(LED_HTTP_PORT);
bool mapped[LED_COUNT] = {};
bool haveMapping = false;
bool safeState = true;
uint32_t lastCommand = 0;
uint32_t lastWifiAttempt = 0;
uint32_t lastStatus = 0;

void showUnknown() {
#if !LED_SIMULATION
  pixels.clear();
  for (uint16_t i = 0; i < LED_COUNT; ++i) {
    if (!haveMapping || mapped[i]) pixels.setPixelColor(i, pixels.Color(255, 255, 0));
  }
  pixels.show();
#endif
  safeState = true;
}

void rejectCommand(const char* reason) {
  server.send(400, "application/json", String("{\"ok\":false,\"error\":\"") + reason + "\"}");
}

void receiveLeds() {
  const String& body = server.arg("plain");
  if (body.length() == 0 || body.length() > 32768) {
    rejectCommand("Corpo vazio ou grande demais.");
    return;
  }
  JsonDocument document;
  if (deserializeJson(document, body, DeserializationOption::NestingLimit(5))) {
    rejectCommand("JSON invalido.");
    return;
  }
  JsonArrayConst leds = document["leds"].as<JsonArrayConst>();
  if (!document["schema_version"].is<int>() || document["schema_version"].as<int>() != 1 ||
      leds.isNull() || leds.size() == 0 || leds.size() > LED_COUNT) {
    rejectCommand("Versao ou lista de LEDs invalida.");
    return;
  }
  // Valide o pacote inteiro antes de mudar qualquer pixel ou renovar o watchdog.
  bool nextMapped[LED_COUNT] = {};
  for (JsonObjectConst led : leds) {
    if (!led["index"].is<int>()) { rejectCommand("Indice invalido."); return; }
    int index = led["index"];
    if (index < 0 || index >= LED_COUNT || nextMapped[index]) {
      rejectCommand("Indice repetido ou fora da fita."); return;
    }
    const char* state = led["state"] | "";
    if (strcmp(state, "free") && strcmp(state, "occupied") && strcmp(state, "unknown")) {
      rejectCommand("Estado invalido."); return;
    }
    JsonArrayConst rgb = led["rgb"].as<JsonArrayConst>();
    if (rgb.isNull() || rgb.size() != 3) { rejectCommand("Cor invalida."); return; }
    for (JsonVariantConst channel : rgb) {
      if (!channel.is<int>() || channel.as<int>() < 0 || channel.as<int>() > 255) {
        rejectCommand("Canal RGB invalido."); return;
      }
    }
    nextMapped[index] = true;
  }
#if !LED_SIMULATION
  pixels.clear();
  for (JsonObjectConst led : leds) {
    JsonArrayConst rgb = led["rgb"].as<JsonArrayConst>();
    pixels.setPixelColor(led["index"].as<uint16_t>(),
                        pixels.Color(rgb[0].as<uint8_t>(), rgb[1].as<uint8_t>(), rgb[2].as<uint8_t>()));
  }
  pixels.show();
#endif
  memcpy(mapped, nextMapped, sizeof(mapped));
  haveMapping = true;
  lastCommand = millis();
  safeState = false;
  JsonDocument acknowledgement;
  acknowledgement["ok"] = true;
  acknowledgement["applied"] = leds.size();
  acknowledgement["simulation"] = bool(LED_SIMULATION);
  acknowledgement["led_count"] = LED_COUNT;
  String response;
  serializeJson(acknowledgement, response);
  server.send(200, "application/json", response);
}

void setup() {
  Serial.begin(115200);
  Serial.println("\nControlador de LEDs ESP8266.");
#if !LED_SIMULATION
  pixels.begin();
  pixels.setBrightness(LED_BRIGHTNESS);
#endif
  showUnknown();
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  if (strlen(WIFI_SSID)) WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  else Serial.println("Configure WIFI_SSID e WIFI_PASSWORD em config.local.h.");
  server.on("/leds", HTTP_POST, receiveLeds);
  server.on("/health", HTTP_GET, []() {
    JsonDocument health;
    health["ok"] = true;
    health["simulation"] = bool(LED_SIMULATION);
    health["led_count"] = LED_COUNT;
    health["safe_state"] = safeState;
    health["command_timeout_ms"] = LED_COMMAND_TIMEOUT_MS;
    String response;
    serializeJson(health, response);
    server.send(200, "application/json", response);
  });
  server.begin();
}

void loop() {
  server.handleClient();
  const uint32_t now = millis();
  if (!safeState && (WiFi.status() != WL_CONNECTED || now - lastCommand >= LED_COMMAND_TIMEOUT_MS)) {
    showUnknown();
    Serial.println("Sem comandos recentes: LEDs desconhecidos (amarelo).");
  }
  if (WiFi.status() != WL_CONNECTED && strlen(WIFI_SSID) && now - lastWifiAttempt >= 10000) {
    lastWifiAttempt = now;
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  }
  if (now - lastStatus >= 5000) {
    lastStatus = now;
    Serial.printf("Modo: %s; LEDs: %u; Wi-Fi: %s\n", LED_SIMULATION ? "simulacao" : "hardware",
                  unsigned(LED_COUNT), WiFi.status() == WL_CONNECTED ? "conectado" : "aguardando");
    if (WiFi.status() == WL_CONNECTED) {
      Serial.print("Controlador: http://"); Serial.println(WiFi.localIP());
    }
  }
  delay(1);
}
