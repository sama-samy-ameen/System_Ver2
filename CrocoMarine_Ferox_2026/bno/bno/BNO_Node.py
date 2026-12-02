#!/usr/bin/python3

import rclpy
import os

from rclpy.node import Node
from custom_interfaces.msg import Bno

from bno.examples.simpletest import get_calibration, get_readings


class BNO_Node(Node):

    def __init__(self):

        super().__init__("BNO_Node")

        self.get_logger().info("BNO Node has started")
	#self.get_logger().info(f"working in {os.getcwd()}")

        self.pub = self.create_publisher(Bno, "/BNO_to_main", 10)

        self.create_timer(0.02, self.BNO_Get)
    
    def BNO_Get(self):
        msg = Bno()
        msg.calibration = get_calibration()
        yaw, roll, pitch = get_readings()
        msg.pitch = pitch
        msg.roll = roll
        msg.yaw = yaw
	
        self.get_logger().info(str(msg))

        self.pub.publish(msg)


def main():
    rclpy.init()

    BNO = BNO_Node()

    rclpy.spin(BNO)

    rclpy.shutdown()


if __name__ == "__main__":
    main()
