#! /usr/bin/python3

###########################################################################################
## This script is for creating a ROS node that uses the joystick controller class to     ##
## periodically send commands to the main system node                                    ##
###########################################################################################

from joystick.joystick_controller import Joystick
import rclpy
from rclpy.node import Node
from custom_interfaces.msg import JoyRead


class controller_node(Node):
    def __init__(self, Joystick):
        super().__init__("joystick_node")

        self.joystick = Joystick

        self.get_logger().info("Joystick Node has been started")
        self.get_logger().info("Attempting to connect to joystick...")
        self.joystick.connect_controller()
        self.get_logger().info("Joystick connected successfully")

        self.command_publisher = self.create_publisher(
            JoyRead,
            "/joystick_to_main",
            10
        )

        timer_period = 0.05
        self.timer = self.create_timer(timer_period, self.timer_callback)

    def timer_callback(self):
        self.joystick.event_type_check()

        if self.joystick.check_buffer():
            self.command_publisher.publish(self.joystick.msg)
            print ('published', self.joystick.msg)
            self.joystick.msg_buffer.buttons = self.joystick.msg.buttons
            self.joystick.msg_buffer.axis = self.joystick.msg.axis
            self.joystick.msg_buffer.max_speed = self.joystick.msg.max_speed



def main(args=None):
    rclpy.init(args=args)

    joystick_controller = Joystick()
    joystick_node = controller_node(joystick_controller)

    rclpy.spin(joystick_node)

    rclpy.shutdown()