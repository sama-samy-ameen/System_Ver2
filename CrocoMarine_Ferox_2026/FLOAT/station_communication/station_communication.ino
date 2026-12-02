#include <esp_now.h>
#include <WiFi.h>

uint8_t broadcastAddress[] = { 0xD0, 0xEF, 0x76, 0x48, 0x35, 0xB4 };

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

struct_message myDataToSend;
struct_message incomingData;
esp_now_peer_info_t peerInfo;

void OnDataSent(const esp_now_send_info_t *info, esp_now_send_status_t status) {
	Serial.print("\r\nLast Packet Send Status:\t");
	Serial.println(status == ESP_NOW_SEND_SUCCESS ? "Delivery Success" : "Delivery Fail");
}

void OnDataRecv(const esp_now_recv_info_t *info, const uint8_t *incoming, int len) {
	if (len < (int)sizeof(incomingData)) {
		return;
	}
	memcpy(&incomingData, incoming, sizeof(incomingData));

	if (incomingData.is_telemetry) {
		Serial.print("DATA,");
		Serial.print(incomingData.time_s, 3);
		Serial.print(",");
		Serial.print(incomingData.pressure_kpa, 3);
		Serial.print(",");
		Serial.println(incomingData.depth_m, 3);
	} else if (incomingData.has_message && incomingData.message[0] != '\0') {
		if (strcmp(incomingData.message, "DOWNLOAD_DONE") == 0) {
			Serial.println("DONE");
		} else {
			Serial.print("MSG:");
			Serial.println(incomingData.message);
		}
	}
}

void setup() {
	Serial.begin(115200);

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
	myDataToSend.id = 2;
	while (Serial.available()) {
		char cmd = (char)Serial.read();
		if (cmd != '1' && cmd != '2') {
			continue;
		}

		myDataToSend.command = cmd - '0';
		myDataToSend.has_message = 0;
		myDataToSend.is_telemetry = 0;
		myDataToSend.time_s = 0.0f;
		myDataToSend.pressure_kpa = 0.0f;
		myDataToSend.depth_m = 0.0f;
		myDataToSend.message[0] = '\0';

		esp_err_t result = esp_now_send(broadcastAddress, (uint8_t *)&myDataToSend, sizeof(myDataToSend));
		if (result == ESP_OK) {
			Serial.println("Sent with success");
		} else {
			Serial.println("Error sending the data");
		}
	}
	delay(100);
}
