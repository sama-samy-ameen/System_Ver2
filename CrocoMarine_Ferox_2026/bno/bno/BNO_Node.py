#!/usr/bin/python3

import rclpy
import os

from rclpy.node import Node
from custom_interfaces.msg import Bno
from bno.sensor_reading.OAK_current_orientation import get_quat_readings

#from bno.examples.simpletest import get_calibration, get_readings


class BNO_Node(Node):

    def __init__(self):

        super().__init__("BNO_Node")

        self.get_logger().info("BNO Node has started")
	#self.get_logger().info(f"working in {os.getcwd()}")

        self.pub = self.create_publisher(Bno, "/BNO_to_main", 10)

        self.create_timer(0.02, self.BNO_Get)
    
    def BNO_Get(self):
        msg = Bno()
        orientation = get_quat_readings()
        msg.w = orientation[0]
        msg.x = orientation[1]
        msg.y = orientation[2]
        msg.z = orientation[3]
       

        self.get_logger().info(str(msg))

        self.pub.publish(msg)


def main():
    rclpy.init()

    BNO = BNO_Node()

    rclpy.spin(BNO)

    rclpy.shutdown()


if __name__ == "__main__":
    main()
