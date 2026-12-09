
/*
  ESP32 - Monitoreo de calidad del agua
  Envio de datos a Supabase Edge Function
  Cada 60 segundos
*/

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <math.h>

// ===== CONFIGURACION WIFI =====

const char* WIFI_SSID = "LAPDEVAL 5767";
const char* WIFI_PASSWORD = "pimienta01!";

// ===== CONFIGURACION SUPABASE =====

const char* DEVICE_API_KEY = "ASFTRDS3245HY78JI987654FGHUIOPO9876";

const char* API_URL =
  "https://wztadzkdpceguvpmpkmw.supabase.co/functions/v1/hyper-service";

const char* DEVICE_ID = "esp32_001";

// ===== PINES =====

const int PIN_TEMPERATURA = 4;
const int PIN_PH = 34;
const int PIN_TURBIDEZ = 35;
const int PIN_TDS = 33;

// ===== CALIBRACION PH =====

const float VOLTAJE_PH7 = 1.551f;
const float VOLTAJE_PH4 = 1.960f;

// ===== INTERVALOS =====

const unsigned long SEND_INTERVAL_MS = 60000UL;
const unsigned long WIFI_RETRY_MS = 10000UL;

// ===== TEMPERATURA =====

OneWire oneWire(PIN_TEMPERATURA);
DallasTemperature sensoresTemperatura(&oneWire);

// ===== VARIABLES =====

unsigned long ultimoEnvio = 0;
unsigned long ultimoIntentoWiFi = 0;

bool primerEnvio = true;

// ===== LECTURA DE VOLTAJE =====

float leerVoltajePromedio(int pin, int muestras = 20) {
  unsigned long sumaMV = 0;

  for (int i = 0; i < muestras; i++) {
    sumaMV += analogReadMilliVolts(pin);
    delay(20);
  }

  return (sumaMV / float(muestras)) / 1000.0f;
}

// ===== LECTURA ADC =====

float leerADCpromedio(int pin, int muestras = 20) {
  unsigned long suma = 0;

  for (int i = 0; i < muestras; i++) {
    suma += analogRead(pin);
    delay(20);
  }

  return suma / float(muestras);
}

// ===== CONEXION WIFI =====

void conectarWiFi() {
  if (WiFi.status() == WL_CONNECTED) {
    return;
  }

  Serial.print("Conectando a WiFi: ");
  Serial.println(WIFI_SSID);

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  ultimoIntentoWiFi = millis();
}

// ===== MEDICIONES Y ENVIO =====

void medirYEnviar() {

  // TEMPERATURA
  sensoresTemperatura.requestTemperatures();

  float temperatura =
    sensoresTemperatura.getTempCByIndex(0);

  bool temperaturaValida =
    temperatura != DEVICE_DISCONNECTED_C &&
    !isnan(temperatura) &&
    temperatura >= -55.0f &&
    temperatura <= 125.0f;

  // PH
  float voltajePH =
    leerVoltajePromedio(PIN_PH);

  float ph =
    7.0f + (4.0f - 7.0f) *
    (voltajePH - VOLTAJE_PH7) /
    (VOLTAJE_PH4 - VOLTAJE_PH7);

  // TURBIDEZ
  float voltajeTurbidez =
    leerVoltajePromedio(PIN_TURBIDEZ);

  float adcTurbidez =
    leerADCpromedio(PIN_TURBIDEZ);

  // TDS
  float voltajeTDS =
    leerVoltajePromedio(PIN_TDS);

  // ===== MONITOR SERIAL =====

  Serial.println("\n--- Mediciones ---");

  if (temperaturaValida) {
    Serial.printf(
      "Temperatura: %.2f C\n",
      temperatura
    );
  } else {
    Serial.println("Temperatura: ERROR");
  }

  Serial.printf(
    "pH: %.2f | Voltaje: %.3f V\n",
    ph, voltajePH
  );

  Serial.printf(
    "Turbidez: ADC %.0f | %.3f V\n",
    adcTurbidez, voltajeTurbidez
  );

  Serial.printf(
    "TDS: %.3f V (sin calibracion ppm)\n",
    voltajeTDS
  );

  // ===== VALIDACIONES =====

  if (!temperaturaValida) {
    Serial.println(
      "No se envia: temperatura invalida."
    );
    return;
  }

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println(
      "No se envia: WiFi desconectado."
    );
    return;
  }

  // ===== JSON PARA SUPABASE =====

  String json =
    "{\"device_id\":\"" +
    String(DEVICE_ID) + "\"";

  json +=
    ",\"temperature_c\":" +
    String(temperatura, 2);

  json += ",\"ph\":";

  if (isfinite(ph) && ph >= 0.0f && ph <= 14.0f) {
    json += String(ph, 2);
  } else {
    json += "null";
    Serial.println(
      "pH fuera de rango: se envia null"
    );
  }

  json +=
    ",\"turbidity_adc\":" +
    String(adcTurbidez, 0);

  json +=
    ",\"tds_voltage\":" +
    String(voltajeTDS, 3);

  json += "}";

  Serial.println("Enviando mediciones...");

  // ===== HTTPS =====

  WiFiClientSecure cliente;

  // Solo para prototipo.
  // No valida el certificado TLS.
  cliente.setInsecure();
  cliente.setTimeout(10000);

  HTTPClient http;
  http.setTimeout(10000);

  if (!http.begin(cliente, API_URL)) {
    Serial.println(
      "No se pudo iniciar HTTPS."
    );
    return;
  }

  http.addHeader(
    "Content-Type",
    "application/json"
  );

  http.addHeader(
    "x-device-key",
    DEVICE_API_KEY
  );

  int estado = http.POST(json);

  if (estado == 200 || estado == 201) {

    Serial.printf(
      "Supabase respondio HTTP %d\n",
      estado
    );

    Serial.println(
      "Datos enviados correctamente a Supabase."
    );

  } else if (estado > 0) {

    Serial.printf(
      "Error HTTP %d: %s\n",
      estado,
      http.getString().c_str()
    );

  } else {

    Serial.print("Error de conexion: ");
    Serial.println(
      http.errorToString(estado)
    );
  }

  http.end();
}

// ===== SETUP =====

void setup() {

  Serial.begin(115200);

  analogReadResolution(12);

  sensoresTemperatura.begin();

  WiFi.mode(WIFI_STA);

  conectarWiFi();
}

// ===== LOOP =====

void loop() {

  unsigned long ahora = millis();

  if (WiFi.status() != WL_CONNECTED &&
      ahora - ultimoIntentoWiFi >= WIFI_RETRY_MS) {

    WiFi.disconnect();
    conectarWiFi();
  }

  if (primerEnvio ||
      ahora - ultimoEnvio >= SEND_INTERVAL_MS) {

    primerEnvio = false;
    ultimoEnvio = ahora;

    medirYEnviar();
  }

  delay(100);
}
