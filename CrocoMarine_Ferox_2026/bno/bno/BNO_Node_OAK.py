#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
from custom_interfaces.msg import Bno
import math
import numpy as np

def quaternion_to_euler(qx, qy, qz, qw):
    """
    Convert quaternion to yaw, pitch, roll (degrees)
    Standard ROS 2 sensor_msgs/Imu order is (x, y, z, w)
    """
    # Roll (X)
    sinr_cosp = 2 * (qw * qx + qy * qz)
    cosr_cosp = 1 - 2 * (qx * qx + qy * qy)
    roll = math.atan2(sinr_cosp, cosr_cosp)

    # Pitch (Y)
    sinp = 2 * (qw * qy - qz * qx)
    if abs(sinp) >= 1:
        pitch = math.copysign(math.pi / 2, sinp)
    else:
        pitch = math.asin(sinp)

    # Yaw (Z)
    siny_cosp = 2 * (qw * qz + qx * qy)
    cosy_cosp = 1 - 2 * (qy * qy + qz * qz)
    yaw = math.atan2(siny_cosp, cosy_cosp)

    return (
        math.degrees(yaw),
        math.degrees(pitch),
        math.degrees(roll),
    )

def quaternion_to_tilt(qx, qy, qz, qw):
    """
    Continuous forward/back tilt.
    Range: -180 to +180 degrees
    """

    # Gravity vector
    gx = 2 * (qx * qz - qw * qy)
    gz = qw*qw - qx*qx - qy*qy + qz*qz

    # Continuous tilt
    tilt = math.atan2(-gx, gz)

    return math.degrees(tilt)


class BNO_Node(Node):

    def __init__(self):
        super().__init__("BNO_Node")
        self.get_logger().info("BNO Node has started (Subscribed to /camera/imu/data)")

        # Output Publisher
        self.pub = self.create_publisher(Bno, "/BNO_to_main", 10)

        # Input Subscriber (Subscribing to the pre-existing camera IMU topic)
        self.sub = self.create_subscription(
            Imu,
            "/camera/imu/data",
            self.imu_callback,
            10
        )

        # Latest tracking state values
        self.yaw = 0.0
        self.pitch = 0.0
        self.roll = 0.0
        self.tilt = 0.0

    def imu_callback(self, msg):
        # 1. Grab quaternion components from the incoming ROS 2 message
        qx = msg.orientation.x
        qy = msg.orientation.y
        qz = msg.orientation.z
        qw = msg.orientation.w

        # Safety check: if orientation is unpopulated (all zeros), log a warning and skip
        if qx == 0.0 and qy == 0.0 and qz == 0.0 and qw == 0.0:
            self.get_logger().warn("Received empty orientation! Make sure 'imu.i_enable_rotation:=true' is set on the camera node.", throttle_duration_sec=5)
            return

        # 2. Calculate Euler Angles
        self.yaw, self.pitch, self.roll = quaternion_to_euler(qx, qy, qz, qw)
        self.tilt = quaternion_to_tilt(qx, qy, qz, qw)

        # 3. Repack and Publish straight to your custom interface
        out_msg = Bno()
        out_msg.calibration = np.array([3, 3, 3, 3], dtype=np.uint16)
        out_msg.yaw = self.yaw
        #out_msg.pitch = self.pitch
        out_msg.pitch = self.tilt
        out_msg.roll = self.roll

        self.pub.publish(out_msg)

        # Output to console
        self.get_logger().info(
                f"Yaw: {self.yaw:.2f} | tilt: {self.tilt:.2f} | pitch: {self.pitch:.2f} | Roll: {self.roll:.2f}"
        )


def main():
    rclpy.init()
    node = BNO_Node()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
