#include <WiFi.h>
#include <PubSubClient.h>

// ==========================================
// 1. PIN AND NETWORK CONFIGURATION
// ==========================================
#define POTE_PIN 39   // VN Pin for Potentiometer (ADC1)
#define LED_PIN 32    // Pin for Alert LED

const char* ssid = "YOUR_Wi-Fi_HERE";      
const char* password = "YOUR_PASSWORD_HERE";  

// ==========================================
// 2. MQTT CONFIGURATION (Public Broker)
// ==========================================
const char* mqtt_server = "broker.hivemq.com";
const char* topic_publicar = "hackathon/bomba/sensores";
const char* topic_suscribir = "hackathon/bomba/control";

WiFiClient espClient;
PubSubClient client(espClient);

unsigned long lastMsg = 0;

// Function triggered when a message arrives from the Agent (Python)
void callback(char* topic, byte* payload, unsigned int length) {
  String mensaje = "";
  for (int i = 0; i < length; i++) {
    mensaje += (char)payload[i];
  }
  
  // Print for debugging
  Serial.print("Order received from server: ");
  Serial.println(mensaje);

  // Check if the message contains a PWM power instruction
  if (mensaje.startsWith("PWM:")) {
    // Extract the number after "PWM:"
    String valorStr = mensaje.substring(4);
    int potenciaPorcentaje = valorStr.toInt(); // Convert to number 0-100
    
    // Safety: limit range between 0 and 100
    if (potenciaPorcentaje < 0) potenciaPorcentaje = 0;
    if (potenciaPorcentaje > 100) potenciaPorcentaje = 100;

    // Map the percentage (0-100) to an 8-bit PWM value (0-255) for ESP32
    int valorPWM = map(potenciaPorcentaje, 0, 100, 0, 255);

    // Apply proportional voltage to LED
    analogWrite(LED_PIN, valorPWM);
    
    Serial.print("-> PUMP POWER SET TO: ");
    Serial.print(potenciaPorcentaje);
    Serial.println("%");
  } 
  else if (mensaje == "Normal") {
    // Turn off completely
    analogWrite(LED_PIN, 0);
    Serial.println("-> SYSTEM STABLE (PUMP OFF)");
  }
}

// Function to connect and reconnect to Wi-Fi and MQTT
void reconnect() {
  while (!client.connected()) {
    Serial.print("Connecting to MQTT...");
    String clientId = "ESP32Client-Hackathon-";
    clientId += String(random(0xffff), HEX);
    
    if (client.connect(clientId.c_str())) {
      Serial.println("connected");
      // Subscribe to agent orders
      client.subscribe(topic_suscribir);
    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      Serial.println(" trying again in 5 seconds");
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW); // LED off by default

  // Wi-Fi Connection
  Serial.println();
  Serial.print("Connecting to ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected");

  // MQTT Configuration
  client.setServer(mqtt_server, 1883);
  client.setCallback(callback);
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop(); // Keep MQTT connection alive

  // Send data every 4 seconds without using delay() to avoid blocking reception
  unsigned long now = millis();
  if (now - lastMsg > 4000) {
    lastMsg = now;

    // 1. READ POTENTIOMETER AND CALCULATE PRESSURE
    int valorADC = analogRead(POTE_PIN); // Reads from 0 to 4095
    
    // Map ADC to a range of 10.0 to 18.0 PSI to simulate pressure
    float presionPSI = (valorADC / 4095.0) * 8.0 + 10.0;
    
    // Simulate constant vibration with slight variation
    int vibracionHZ = random(115, 125);

    // 2. PACKAGE INTO JSON MANUALLY
    String payload = "{";
    payload += "\"sensor_id\": \"Bomba_Principal\", ";
    payload += "\"presion_psi\": " + String(presionPSI, 1) + ", ";
    payload += "\"vibracion_hz\": " + String(vibracionHZ);
    payload += "}";

    // 3. SEND TO MQTT BROKER
    Serial.print("Sending telemetry: ");
    Serial.println(payload);
    client.publish(topic_publicar, payload.c_str());
  }
}