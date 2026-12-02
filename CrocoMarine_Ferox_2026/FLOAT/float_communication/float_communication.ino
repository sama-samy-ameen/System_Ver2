#include <esp_now.h>
#include <Wire.h>
#include "MS5837.h"
#include <WiFi.h>

const int motor_speed = 27;
const int motor_direction_1 = 25;
const int motor_direction_2 = 26;

uint8_t broadcastAddress[] = { 0x08, 0x3A, 0xF2, 0x8F, 0xA7, 0x3C };

const char float_message[] = "we creep in deep";

const float TARGET_DEEP_M = 2.0f;
const float TARGET_SHALLOW_M = 0.4f;
const float DEPTH_TOLERANCE_M = 0.1f;
const unsigned long HOLD_TIME_MS = 30000;
const unsigned long SAMPLE_INTERVAL_MS = 250;
const unsigned long DOWNLOAD_INTERVAL_MS = 50;
const size_t MAX_SAMPLES = 720;

typedef struct struct_message {
  int id;
  int command;
  uint8_t has_message;
  uint8_t is_telemetry;
  float time_s;
  float pressure_kpa;
  float depth_m;
  char message[64];
} struct_message;

struct TelemetrySample {
  float time_s;
  float pressure_kpa;
  float depth_m;
};

enum MissionState {
  IDLE,
  PROFILE_1_DESCEND,
  PROFILE_1_HOLD_DEEP,
  PROFILE_1_ASCEND,
  PROFILE_1_HOLD_SHALLOW,
  PROFILE_2_DESCEND,
  PROFILE_2_HOLD_DEEP,
  PROFILE_2_ASCEND,
  PROFILE_2_HOLD_SHALLOW,
  COMPLETE
};

struct_message myDataToSend;
struct_message incomingData;
TelemetrySample samples[MAX_SAMPLES];
MS5837 sensor;
esp_now_peer_info_t peerInfo;

MissionState mission_state = IDLE;
unsigned long mission_started_ms = 0;
unsigned long mission_state_started_ms = 0;
unsigned long last_sample_ms = 0;
unsigned long last_download_ms = 0;
size_t sample_count = 0;
size_t download_index = 0;
bool mission_active = false;
bool download_pending = false;
bool sensor_ready = false;

float last_pressure_kpa = 0.0f;
float last_depth_m = 0.0f;

void motor_brake() {
  digitalWrite(motor_direction_1, HIGH);
  digitalWrite(motor_direction_2, HIGH);
  analogWrite(motor_speed, 0);
}

void motor_clock_wise() {
  digitalWrite(motor_direction_1, HIGH);
  digitalWrite(motor_direction_2, LOW);
  for (int s = 0; s < 255; s += 10) {
    analogWrite(motor_speed, s);
    delay(100);
  }
}

void motor_anti_clock_wise() {
  digitalWrite(motor_direction_1, LOW);
  digitalWrite(motor_direction_2, HIGH);
  for (int s = 0; s < 255; s += 10) {
    analogWrite(motor_speed, s);
    delay(100);
  }
}

void motor_descend() {
  motor_anti_clock_wise();
}

void motor_ascend() {
  motor_clock_wise();
}

void motor_stop() {
  motor_brake();
}

void send_text_message(const char *text) {
  myDataToSend.id = 1;
  myDataToSend.command = 0;
  myDataToSend.has_message = 1;
  myDataToSend.is_telemetry = 0;
  myDataToSend.time_s = 0.0f;
  myDataToSend.pressure_kpa = 0.0f;
  myDataToSend.depth_m = 0.0f;
  strncpy(myDataToSend.message, text, sizeof(myDataToSend.message) - 1);
  myDataToSend.message[sizeof(myDataToSend.message) - 1] = '\0';
  esp_now_send(broadcastAddress, (uint8_t *)&myDataToSend, sizeof(myDataToSend));
}

bool refresh_sensor_cache() {
  if (!sensor_ready) {
    return false;
  }

  sensor.read();
  last_pressure_kpa = sensor.pressure();
  last_depth_m = sensor.depth();
  return true;
}

void OnDataSent(const esp_now_send_info_t *info, esp_now_send_status_t status) {
  Serial.print("\r\nLast Packet Send Status:\t");
  Serial.println(status == ESP_NOW_SEND_SUCCESS ? "Delivery Success" : "Delivery Fail");
}

void OnDataRecv(const esp_now_recv_info_t *info, const uint8_t *incoming, int len) {
  if (len < (int)sizeof(incomingData)) {
    return;
  }
  memcpy(&incomingData, incoming, sizeof(incomingData));

  if (incomingData.command == 1) {
    sample_count = 0;
    download_index = 0;
    download_pending = false;
    mission_active = true;
    mission_state = PROFILE_1_DESCEND;
    mission_started_ms = millis();
    mission_state_started_ms = mission_started_ms;
    last_sample_ms = 0;
    Serial.println("MISSION STARTED");
    send_text_message(float_message);
  } else if (incomingData.command == 2) {
    if (sample_count > 0) {
      download_pending = true;
      download_index = 0;
      last_download_ms = 0;
      Serial.println("DOWNLOAD REQUESTED");
    } else {
      Serial.println("NO DATA TO DOWNLOAD");
    }
  }
}

float read_pressure_kpa() {
  return last_pressure_kpa;
}

float read_depth_m() {
  return last_depth_m;
}

bool within_target(float depth, float target) {
  return depth >= (target - DEPTH_TOLERANCE_M) && depth <= (target + DEPTH_TOLERANCE_M);
}

void store_sample(unsigned long now_ms) {
  if (sample_count >= MAX_SAMPLES) {
    return;
  }

  refresh_sensor_cache();
  samples[sample_count].time_s = (now_ms - mission_started_ms) / 1000.0f;
  samples[sample_count].pressure_kpa = read_pressure_kpa();
  samples[sample_count].depth_m = read_depth_m();
  sample_count++;
}

void update_mission(unsigned long now_ms) {
  if (!mission_active) {
    motor_stop();
    return;
  }

  refresh_sensor_cache();
  float depth = read_depth_m();
  bool target_reached = false;

  switch (mission_state) {
    case PROFILE_1_DESCEND:
    case PROFILE_2_DESCEND:
      if (depth < TARGET_DEEP_M - DEPTH_TOLERANCE_M) {
        motor_descend();
      } else {
        motor_stop();
        target_reached = true;
      }
      if (target_reached) {
        mission_state = (mission_state == PROFILE_1_DESCEND) ? PROFILE_1_HOLD_DEEP : PROFILE_2_HOLD_DEEP;
        mission_state_started_ms = now_ms;
      }
      break;

    case PROFILE_1_HOLD_DEEP:
    case PROFILE_2_HOLD_DEEP:
      if (!within_target(depth, TARGET_DEEP_M)) {
        if (depth < TARGET_DEEP_M) {
          motor_descend();
        } else {
          motor_ascend();
        }
      } else {
        motor_stop();
      }
      if (now_ms - mission_state_started_ms >= HOLD_TIME_MS) {
        mission_state = (mission_state == PROFILE_1_HOLD_DEEP) ? PROFILE_1_ASCEND : PROFILE_2_ASCEND;
        mission_state_started_ms = now_ms;
      }
      break;

    case PROFILE_1_ASCEND:
    case PROFILE_2_ASCEND:
      if (depth > TARGET_SHALLOW_M + DEPTH_TOLERANCE_M) {
        motor_ascend();
      } else {
        motor_stop();
        target_reached = true;
      }
      if (target_reached) {
        mission_state = (mission_state == PROFILE_1_ASCEND) ? PROFILE_1_HOLD_SHALLOW : PROFILE_2_HOLD_SHALLOW;
        mission_state_started_ms = now_ms;
      }
      break;

    case PROFILE_1_HOLD_SHALLOW:
      if (!within_target(depth, TARGET_SHALLOW_M)) {
        if (depth < TARGET_SHALLOW_M) {
          motor_descend();
        } else {
          motor_ascend();
        }
      } else {
        motor_stop();
      }
      if (now_ms - mission_state_started_ms >= HOLD_TIME_MS) {
        mission_state = PROFILE_2_DESCEND;
        mission_state_started_ms = now_ms;
      }
      break;

    case PROFILE_2_HOLD_SHALLOW:
      if (!within_target(depth, TARGET_SHALLOW_M)) {
        if (depth < TARGET_SHALLOW_M) {
          motor_descend();
        } else {
          motor_ascend();
        }
      } else {
        motor_stop();
      }
      if (now_ms - mission_state_started_ms >= HOLD_TIME_MS) {
        mission_state = COMPLETE;
        mission_active = false;
        motor_stop();
        Serial.println("MISSION COMPLETE");
      }
      break;

    case COMPLETE:
      motor_stop();
      break;

    case IDLE:
    default:
      motor_stop();
      break;
  }

  if (mission_active && (last_sample_ms == 0 || now_ms - last_sample_ms >= SAMPLE_INTERVAL_MS)) {
    store_sample(now_ms);
    last_sample_ms = now_ms;
  }
}

void send_telemetry_sample(float time_s, float pressure_kpa, float depth_m) {
  myDataToSend.id = 1;
  myDataToSend.command = 0;
  myDataToSend.has_message = 0;
  myDataToSend.is_telemetry = 1;
  myDataToSend.time_s = time_s;
  myDataToSend.pressure_kpa = pressure_kpa;
  myDataToSend.depth_m = depth_m;
  myDataToSend.message[0] = '\0';
  esp_now_send(broadcastAddress, (uint8_t *)&myDataToSend, sizeof(myDataToSend));
}

void setup() {
  Serial.begin(115200);
  Wire.begin();

  if (!sensor.init()) {
    sensor_ready = false;
    Serial.println("MS5837 sensor init failed");
  } else {
    sensor_ready = true;
    sensor.setModel(MS5837::MS5837_30BA);
    sensor.setFluidDensity(997.0f);
    Serial.println("MS5837 sensor initialized");
  }

  pinMode(2, OUTPUT);
  digitalWrite(2, HIGH);
  delay(1000);
  digitalWrite(2, LOW);

  pinMode(motor_direction_1, OUTPUT);
  pinMode(motor_direction_2, OUTPUT);
  pinMode(motor_speed, OUTPUT);

  WiFi.mode(WIFI_STA);
  if (esp_now_init() != ESP_OK) {
    Serial.println("Error initializing ESP-NOW");
    return;
  }

  esp_now_register_send_cb(OnDataSent);
  esp_now_register_recv_cb(OnDataRecv);

  memcpy(peerInfo.peer_addr, broadcastAddress, 6);
  peerInfo.channel = 0;
  peerInfo.encrypt = false;

  if (esp_now_add_peer(&peerInfo) != ESP_OK) {
    Serial.println("Failed to add peer");
    return;
  }
}

void loop() {
  unsigned long now_ms = millis();
  update_mission(now_ms);

  if (download_pending && download_index < sample_count) {
    if (last_download_ms == 0 || now_ms - last_download_ms >= DOWNLOAD_INTERVAL_MS) {
      send_telemetry_sample(
        samples[download_index].time_s,
        samples[download_index].pressure_kpa,
        samples[download_index].depth_m
      );
      download_index++;
      last_download_ms = now_ms;
    }
  } else if (download_pending && download_index >= sample_count) {
    send_text_message("DOWNLOAD_DONE");
    Serial.println("DOWNLOAD COMPLETE");
    download_pending = false;
  }

  if (sample_count > 0 && !mission_active && !download_pending) {
    motor_stop();
  }

  delay(10);
}
