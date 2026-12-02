#!/usr/bin/python3

import depthai as dai
import math
import rclpy
from rclpy.node import Node
from custom_interfaces.msg import Bno
import numpy as np

def quaternion_to_euler(qw, qx, qy, qz):
    """
    Convert quaternion to yaw, pitch, roll (degrees)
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


class BNO_Node(Node):

    def __init__(self):
        super().__init__("BNO_Node")
        self.get_logger().info("BNO Node has started (DepthAI IMU)")

        self.pub = self.create_publisher(Bno, "/BNO_to_main", 10)

        self.data=[]

        # ---------------- DepthAI Setup ----------------
        pipeline = dai.Pipeline()

        imu = pipeline.create(dai.node.IMU)
        xout = pipeline.create(dai.node.XLinkOut)
        xout.setStreamName("imu")

        imu.enableIMUSensor(dai.IMUSensor.ROTATION_VECTOR, 100)
        imu.setBatchReportThreshold(1)
        imu.setMaxBatchReports(10)

        imu.out.link(xout.input)

        self.device = dai.Device(pipeline)
        self.imu_queue = self.device.getOutputQueue(
            name="imu",
            maxSize=1,
            blocking=False
        )

        # Latest values
        self.yaw = 0.0
        self.pitch = 0.0
        self.roll = 0.0

        # Timer @ 50 Hz
        self.create_timer(0.1, self.BNO_Get)

    def read_imu(self):
        imu_data = self.imu_queue.tryGet()
        if imu_data is None:
            return

        for packet in imu_data.packets:
            rv = packet.rotationVector
            self.yaw, self.pitch, self.roll = quaternion_to_euler(
                rv.real,
                rv.i,
                rv.j,
                rv.k
            )

    def BNO_Get(self):
        self.read_imu()

        msg = Bno()
        msg.calibration = np.array([3, 3, 3, 3], dtype=np.uint16) # DepthAI IMU is internally fused
        msg.yaw = self.yaw
        msg.pitch = self.pitch
        msg.roll = self.roll

        self.pub.publish(msg)

        self.get_logger().info(
            f"Yaw: {self.yaw:.2f} | Pitch: {self.pitch:.2f} | Roll: {self.roll:.2f}"
        )
        #if self.yaw != 0.0:
         #   self.data.append(self.yaw)

        #if len(self.data) %100 == 0 and len(self.data) > 0:
            # print max, min and standard deviation of the data
         #   self.get_logger().info(
         #       f"Data Stats - Max: {max(self.data):.2f}, Min: {min(self.data):.2f}, Std Dev: {np.std(self.data):.2f}"  
          #  )

def main():
    rclpy.init()
    node = BNO_Node()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
