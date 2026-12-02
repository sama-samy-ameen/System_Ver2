#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from custom_interfaces.msg import Raspberry


class MotorTest(Node):

    def __init__(self):
        super().__init__("motor_test")

        self.pub = self.create_publisher(
            Raspberry,
            "/main_to_pico",
            10
        )

        self.state = 0  # 0 = send 50s, 1 = send zeros

        self.timer = self.create_timer(1.0, self.timer_callback)

        self.get_logger().info("Motor Test Node Started")

    def timer_callback(self):

        msg = Raspberry()

        if self.state == 0:
            msg.control_data = [50, 50, 50, 50, 50, 50, 50, 50, 0]
            self.pub.publish(msg)
            self.get_logger().info("Sent: 50s")

            self.state = 1
            self.timer.timer_period_ns = int(1e9)  # next wait = 1 second

        else:
            msg.control_data = [0, 0, 0, 0, 0, 0, 0, 0, 0]
            self.pub.publish(msg)
            self.get_logger().info("Sent: Zeros")

            self.state = 0
            self.timer.timer_period_ns = int(2e9)  # next wait = 2 seconds


def main():
    rclpy.init()
    node = MotorTest()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
