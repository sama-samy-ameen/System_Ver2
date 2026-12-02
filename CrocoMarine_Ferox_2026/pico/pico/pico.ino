// https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json

#include <Servo.h>

// ================== PIN DEFINITIONS ==================
#define BFR_pin 0
#define BFL_pin 7
#define BBR_pin 5
#define BBL_pin 6
#define TFR_pin 8
#define TFL_pin 9
#define TBR_pin 12
#define TBL_pin 11

#define LED1 13
#define LED2 19

#define gripper1 1
#define gripper2 14
#define gripper3 15
#define gripper4 17
#define gripper5 18
#define motor_dir 26
#define motor_pwm 27

// ================== CONSTANTS ==================
#define START_BYTE 0xAA
#define END_BYTE   0x55
#define PACKET_SIZE 20

#define PWM_SPEED 255
// ================== SERVOS ==================
Servo BFR, BFL, BBL, BBR;
Servo TFL, TBL, TFR, TBR;

// ================== DATA ==================
int16_t control_data[9];
bool buttonArr[16];

// soft start memory
int16_t current_speeds[8] = {0};
int16_t last_sent_speeds[8] = {0};  // for feedback change detection

// ====================================================
// ================== SETUP ============================
// ====================================================
void setup() {
  Serial.begin(115200);

  pinMode(gripper1, OUTPUT);
  pinMode(gripper2, OUTPUT);
  pinMode(gripper3, OUTPUT);
  pinMode(gripper4, OUTPUT);
  pinMode(gripper5, OUTPUT);

  pinMode(LED1, OUTPUT);
  pinMode(LED2, OUTPUT);
  pinMode(LED_BUILTIN, OUTPUT);

  pinMode(motor_pwm, OUTPUT);
  pinMode(motor_dir, OUTPUT);

  BFR.attach(BFR_pin);
  BFL.attach(BFL_pin);
  BBR.attach(BBR_pin);
  BBL.attach(BBL_pin);
  TFR.attach(TFR_pin);
  TFL.attach(TFL_pin);
  TBR.attach(TBR_pin);
  TBL.attach(TBL_pin);

  // Neutral ESC signal
  for (int i = 0; i < 8; i++) current_speeds[i] = 0;

  BFR.writeMicroseconds(1500);
  BFL.writeMicroseconds(1500);
  BBR.writeMicroseconds(1500);
  BBL.writeMicroseconds(1500);
  TFR.writeMicroseconds(1500);
  TFL.writeMicroseconds(1500);
  TBR.writeMicroseconds(1500);
  TBL.writeMicroseconds(1500);

  delay(7000); // ESC arming
}

// ====================================================
// ================== LOOP ==============================
// ====================================================
void loop() {
  readSerialPacket();
  motion(control_data);
  sendFeedback(); 
  delay(30);      
}

// ====================================================
// ============== SERIAL PACKET HANDLER ================
// ====================================================
void readSerialPacket() {
  static uint8_t buffer[PACKET_SIZE];
  static uint8_t index = 0;
  static bool receiving = false;

  while (Serial.available()) {
    uint8_t byte_in = Serial.read();

    if (!receiving) {
      if (byte_in == START_BYTE) {
        receiving = true;
        index = 0;
        buffer[index++] = byte_in;
      }
    } else {
      buffer[index++] = byte_in;

      if (index >= PACKET_SIZE) {
        receiving = false;

        if (buffer[PACKET_SIZE - 1] == END_BYTE) {
          parsePacket(buffer);
        }
      }
    }
  }
}

// ====================================================
// ================== PARSE DATA =======================
// ====================================================
void parsePacket(uint8_t *buf) {
  memcpy(control_data, &buf[1], 18);

  int buttons_dec = control_data[8];

  for (int i = 0; i < 16; i++) {
    buttonArr[i] = buttons_dec & 0x01;
    buttons_dec >>= 1;
  }

  control(control_data);
}

// ====================================================
// ================== CONTROL ==========================
// ====================================================
void control(int16_t speeds[9]) {

  if (buttonArr[12]) {
    digitalWrite(LED1, HIGH);
    digitalWrite(LED2, HIGH);
    digitalWrite(LED_BUILTIN, HIGH);
  } else {
    digitalWrite(LED1, LOW);
    digitalWrite(LED2, LOW);
    digitalWrite(LED_BUILTIN, LOW);
  }

  digitalWrite(gripper1, buttonArr[0]);
  digitalWrite(gripper2, buttonArr[1]);
  digitalWrite(gripper3, buttonArr[2]);
  digitalWrite(gripper4, buttonArr[3]);
  digitalWrite(gripper5, buttonArr[11]);
  

  if (buttonArr[9]){
    digitalWrite(motor_dir, HIGH);
    analogWrite(motor_pwm, PWM_SPEED);
  }
  else if (buttonArr[10]){
    digitalWrite(motor_dir, LOW);
    analogWrite(motor_pwm, PWM_SPEED);
  }
  else{
    analogWrite(motor_pwm, 0);
  }
}

// ====================================================
// ================== MOTION ===========================
// ====================================================
void motion(int16_t speeds[9]) {

  for (int i = 0; i < 8; i++) {
    int16_t target = speeds[i];
    int16_t current = current_speeds[i];

    int16_t diff = target - current;

    if (diff > 10) {
      current += 10;
    } 
    else if (diff < -10) {
      current -= 10;
    } 
    else {
      current = target; // final step
    }

    current_speeds[i] = current;
  }

  TFR.writeMicroseconds(1500 + current_speeds[0]);
  TFL.writeMicroseconds(1500 + current_speeds[1]);
  TBR.writeMicroseconds(1500 + current_speeds[2]);
  TBL.writeMicroseconds(1500 + current_speeds[3]);
  BFR.writeMicroseconds(1500 + current_speeds[4]);
  BFL.writeMicroseconds(1500 + current_speeds[5]);
  BBR.writeMicroseconds(1500 + current_speeds[6]);
  BBL.writeMicroseconds(1500 + current_speeds[7]);
}

// ====================================================
// ================== SEND FEEDBACK ====================
// ====================================================
void sendFeedback() {

  bool changed = false;

  // check if any motor changed
  for (int i = 0; i < 8; i++) {
    if (current_speeds[i] != last_sent_speeds[i]) {
      changed = true;
      break;
    }
  }

  // if no change then skip sending
  if (!changed) return;

  // update last sent values
  for (int i = 0; i < 8; i++) last_sent_speeds[i] = current_speeds[i];

  // ================= SEND PACKET =================
  uint8_t packet[PACKET_SIZE];

  packet[0] = START_BYTE;

  memcpy(&packet[1], current_speeds, 16);

  // fake temperature
  int16_t temp = 400;
  memcpy(&packet[17], &temp, 2);

  packet[19] = END_BYTE;

  Serial.write(packet, PACKET_SIZE);
}