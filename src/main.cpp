#include <WiFi.h>
//#include <PubSubClient.h>
#include <HTTPClient.h>
#include <Update.h>
#include "DHT.h"

// ====================== CONFIGURATION ======================
#define WIFI_SSID "Ooredoo42FEBF"
#define WIFI_PASSWORD "NNEFK49DG4&PU"

// #define MQTT_SERVER "192.168.1.10"  // IP du broker MQTT (Raspberry Pi ou PC)
// #define MQTT_PORT 1883
// #define MQTT_TOPIC "esp32/data"

//#define OTA_VERSION_URL "http://192.168.1.10:8080/version"
//#define OTA_FIRMWARE_URL "http://192.168.1.10:8080/firmware"

#define DHTPIN 4
#define DHTTYPE DHT22
#define MQ2_PIN 34



DHT dht(DHTPIN, DHTTYPE);
WiFiClient espClient;
//PubSubClient client(espClient);

String currentVersion = "1.0.0";
// ====================== FONCTIONS ======================

// Connexion Wi-Fi
void setupWiFi() {
  delay(10);
  Serial.println();
  Serial.print("Connexion à ");
  Serial.println(WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connecté !");
  Serial.println(WiFi.localIP());
}

// Connexion MQTT
// void reconnectMQTT() {
//   while (!client.connected()) {
//     Serial.print("Connexion au broker MQTT...");
//     if (client.connect("ESP32_Client")) {
//       Serial.println("Connecté !");
//     } else {
//       Serial.print("Échec, rc=");
//       Serial.print(client.state());
//       Serial.println(" -> nouvelle tentative dans 5s");
//       delay(5000);
//     }
//   }
// }


const int LDR_PIN = 35;       // entrée analogique
const float VCC = 5;        // tension d'alim ESP32
const float R_FIXED = 10000;  // 10kΩ (résistance série)
const float GAMMA = 0.7;      // pente du capteur
const float RL10 = 50;        // résistance @10 lux (kΩ)


float gas_sensor(){
  int gasValue = analogRead(MQ2_PIN);
  float voltage = gasValue / 4095.0 * 5;

  float RL = 10.0; // kΩ
  float Rs = RL * (5 - voltage) / voltage;

  // Calibration : Rs mesuré à 400 ppm
  float R0 = 20.0; // exemple (à ajuster selon ta calibration)

  // Courbe du MQ2 (méthane)
  float a = -2.2;
  float b = 1.9;

  float ratio = Rs / R0;
  float ppm = pow(10, a * log10(ratio) + b);

  return ppm ; 

}
// Renvoie la luminosité (lux)
float ldr_sensor() {
  int analogValue = analogRead(LDR_PIN);
  float voltage = analogValue / 4095.0 * VCC;

  // Évite la division par zéro
  if (voltage <= 0.0) voltage = 0.0001;

  // Résistance de la LDR en ohms
  float resistance = R_FIXED * voltage / (VCC - voltage);

  // Formule Wokwi officielle
  float lux = pow((RL10 * 1000.0 * pow(10, GAMMA)) / resistance, (1.0 / GAMMA));

  return lux;
}
// Lecture des capteurs
String readSensors() {
  float temp = dht.readTemperature();
  float hum = dht.readHumidity();
  int ldr = ldr_sensor() ; 
  float mq2 = analogRead(MQ2_PIN) ; 

  String payload = "{\"temperature\": " + String(temp) +
                   ", \"humidity\": " + String(hum) +
                   ", \"light\": " + String(ldr) +
                   ", \"gas\": " + String(mq2) + "}";

  Serial.println("Payload: " + payload);
  return payload;
}

// Vérifie s'il y a une mise à jour OTA
// void checkForUpdate() {
//   HTTPClient http;
//   http.begin(OTA_VERSION_URL);
//   int httpCode = http.GET();

//   if (httpCode == 200) {
//     String newVersion = http.getString();
//     newVersion.trim();
//     Serial.println("Version actuelle : " + currentVersion + " | Disponible : " + newVersion);

//     if (newVersion != currentVersion) {
//       Serial.println("Nouvelle version détectée ! Téléchargement...");
//       performOTA();
//     }
//   } else {
//     Serial.println("Erreur lors de la vérification OTA : " + String(httpCode));
//   }
//   http.end();
// }

// Téléchargement et mise à jour OTA
// void performOTA() {
//   WiFiClient client;
//   HTTPClient http;
//   http.begin(client, OTA_FIRMWARE_URL);
//   int httpCode = http.GET();

//   if (httpCode == HTTP_CODE_OK) {
//     int contentLength = http.getSize();
//     WiFiClient* stream = http.getStreamPtr();
//     if (!Update.begin(contentLength)) {
//       Serial.println("Échec de Update.begin()");
//       return;
//     }

//     size_t written = Update.writeStream(*stream);
//     if (written == contentLength) {
//       Serial.println("Mise à jour terminée !");
//     } else {
//       Serial.println("Erreur d'écriture OTA !");
//     }

//     if (Update.end()) {
//       if (Update.isFinished()) {
//         Serial.println("Redémarrage...");
//         ESP.restart();
//       } else {
//         Serial.println("Update pas terminée !");
//       }
//     } else {
//       Serial.printf("Erreur OTA : %s\n", Update.errorString());
//     }
//   } else {
//     Serial.println("Erreur HTTP OTA : " + String(httpCode));
//   }
//   http.end();
// }

// ====================== SETUP ======================
void setup() {
  Serial.begin(115200);
  dht.begin();
  setupWiFi();
  //client.setServer(MQTT_SERVER, MQTT_PORT);
}

// ====================== LOOP ======================
void loop() {
  // if (!client.connected()) {
  //   reconnectMQTT();
  // }
  // client.loop();

  // Lecture et envoi des données
  String data = readSensors();
  //client.publish(MQTT_TOPIC, data.c_str());

  // Vérifie OTA toutes les 5 min
  // static unsigned long lastCheck = 0;
  // if (millis() - lastCheck > 300000) {
  //   checkForUpdate();
  //   lastCheck = millis();
  // }

  delay(1500);  // Lecture toutes les 5 secondes
}
