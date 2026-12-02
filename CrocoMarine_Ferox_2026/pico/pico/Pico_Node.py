#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from custom_interfaces.msg import Raspberry, TempFeedback

import serial
import struct
import time


START_BYTE = 0xAA
END_BYTE = 0x55
PACKET_SIZE = 20   # same as pico


class Pico_Node(Node):
    def __init__(self):
        super().__init__("pico_node")
        self.get_logger().info("Pico Node has started")
        #self.new_indices= [2, 6, 4, 0, 3, 7, 1, 5]
        self.new_indices=  [2, 6, 4, 0, 3, 7, 1, 5]

        # ================= SUBSCRIBER =================
        self.sub = self.create_subscription(
            Raspberry,
            "/main_to_pico",
            self.pico_callback,
            10
        )

        # ================= PUBLISHER =================
        self.pub = self.create_publisher(
            TempFeedback,
            "/ROV_feedback_to_station",
            10
        )

        # ================= SERIAL =================
        try:
            self.ser = serial.Serial(
                port='/dev/serial/by-id/usb-Raspberry_Pi_Pico_DE6229121F832735-if00',
                baudrate=115200,
                timeout=0.01   # NON-BLOCKING
            )
            time.sleep(2)
            self.get_logger().info("Serial connection established")
        except serial.SerialException as e:
            self.get_logger().fatal(f"Serial error: {e}")
            raise

        # ================= TIMER (READ LOOP) =================
        self.timer = self.create_timer(0.02, self.read_from_pico)  # 50 Hz

        # buffer for stream parsing
        self.rx_buffer = bytearray()

    # ====================================================
    # ================= SEND TO PICO ======================
    # ====================================================
    def pico_callback(self, msg: Raspberry):
        control = list(msg.control_data)

        # reorder motors
        
        adjusted = [control[i] for i in self.new_indices]
        adjusted.append(control[-1])  # keep last value (buttons)

        if len(adjusted) != 9:
            self.get_logger().error("control_data must contain 9 int16 values")
            return

        try:
            payload = struct.pack('<9h', *adjusted)
            packet = bytes([START_BYTE]) + payload + bytes([END_BYTE])

            self.ser.write(packet)

            self.get_logger().info(f"Sent to Pico: {adjusted}")

        except serial.SerialException as e:
            self.get_logger().error(f"Serial write failed: {e}")

    # ====================================================
    # ================= READ FROM PICO ====================
    # ====================================================
    def read_from_pico(self):
        try:
            # read available bytes
            data = self.ser.read(64)
            if data:
                self.rx_buffer.extend(data)

            # process buffer
            while len(self.rx_buffer) >= PACKET_SIZE:
                # find start byte
                if self.rx_buffer[0] != START_BYTE:
                    self.rx_buffer.pop(0)
                    continue

                # ensure full packet
                if len(self.rx_buffer) < PACKET_SIZE:
                    return

                packet = self.rx_buffer[:PACKET_SIZE]

                # check end byte
                if packet[-1] == END_BYTE:
                    self.parse_feedback(packet)
                    del self.rx_buffer[:PACKET_SIZE]
                else:
                    # bad packet → shift
                    self.rx_buffer.pop(0)

        except serial.SerialException as e:
            self.get_logger().error(f"Serial read failed: {e}")

    # ====================================================
    # ================= PARSE FEEDBACK ====================
    # ====================================================
    def parse_feedback(self, packet):
        try:
            unpacked = struct.unpack('<9h', packet[1:19])

            motor_speeds = list(unpacked[:8])
            temperature = unpacked[8] / 10.0

            # ================= REVERSE MAPPING =================

            original_speeds = [0] * 8
            for i in range(8):
                original_speeds[self.new_indices[i]] = motor_speeds[i]

            # ================= PUBLISH =================
            feedback = TempFeedback()
            feedback.motor_speeds = original_speeds
            feedback.temperature = temperature

            self.pub.publish(feedback)

        except Exception as e:
            self.get_logger().error(f"Parsing error: {e}")

    # ====================================================
    # ================= CLEANUP ===========================
    # ====================================================
    def destroy_node(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
            self.get_logger().info("Serial connection closed")
        super().destroy_node()


# ====================================================
# ================= MAIN =============================
# ====================================================
def main():
    rclpy.init()
    pico = Pico_Node()

    try:
        rclpy.spin(pico)
    except KeyboardInterrupt:
        pass
    finally:
        pico.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
