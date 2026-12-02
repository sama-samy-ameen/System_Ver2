#include <Wire.h>
#include "MS5837.h"
#include <SPI.h>
#include <nRF24L01.h>
#include <RF24.h>

// 1. PIN DEFINITIONS (Matched to your schematic)
#define CE_PIN 4    // Labeled 'CE' on D4
#define CSN_PIN 14  // Labeled 'CSN' on D14 (Pin 26)

RF24 radio(CE_PIN, CSN_PIN);
MS5837 sensor;

const byte address[6] = "00001";

struct SensorData {
  float pressure;
  float temperature;
  float depth;
};

SensorData myData; 

void setup() {
  Serial.begin(115200); 
  Serial.println("System Initializing...");

  // --- SENSOR SETUP (I2C) ---
  // Using default D21 (SDA) and D22 (SCL) as per your schematic
  Wire.begin(21, 22);
  
  while (!sensor.init()) {
    Serial.println("MS5837 Init failed! Check SDA/SCL wiring.");
    delay(2000);
  }

  // UPDATED: Set to 02BA because your schematic says 'Bar02'
  sensor.setModel(MS5837::MS5837_02BA);
  sensor.setFluidDensity(997); 
  Serial.println("Sensor: Bar02 Initialized.");

  // --- NRF24 SETUP (SPI) ---
  // Pins 18(SCK), 19(MISO), 23(MOSI) are standard VSPI
  if (!radio.begin()) {
    Serial.println("nRF24 Hardware not found! Check CE/CSN and SPI pins.");
    while (1); 
  }
  
  radio.openWritingPipe(address);
  radio.setPALevel(RF24_PA_LOW); // Low power for bench testing
  radio.stopListening(); 
  Serial.println("Radio: nRF24L01 Initialized.");
}

void loop() {
  sensor.read();

  myData.pressure = sensor.pressure();
  myData.temperature = sensor.temperature();
  myData.depth = sensor.depth();

  // Local Debug Output
  Serial.print("P: "); Serial.print(myData.pressure);
  Serial.print(" | D: "); Serial.print(myData.depth);
  
  // Send Data
  bool report = radio.write(&myData, sizeof(SensorData));

  if (report) {
    Serial.println(" -> Sent successfully");
  } else {
    Serial.println(" -> Send failed (Receiver off?)");
  }

  delay(500); 
}