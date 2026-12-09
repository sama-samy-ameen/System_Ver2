#!/usr/bin/env python3

# setpoint [1,0,0,0] 
# sending pid value as (yaw,pitch,roll)
# updpating the functions with the errors
# check the msg 
#  




import rclpy
from rclpy.node import Node
from custom_interfaces.msg import Bno, JoyRead, Raspberry, TempFeedback, Vector2
from std_msgs.msg import UInt16

from control.Motion import *
import pandas as pd
from control.PID import *
from PyQt5.QtCore import QThread, pyqtSignal

from bno.sensor_reading.OAK_current_orientation import _ImuReader

from bno.sensor_reading.OAK_error_rv import _ImuReader

import time
import threading

# from main.fix_motors import fix_motors

yawPid_para = [4, 0, 0]
pitchPid_para = [4, 0, 0]
rollPid_para = [4, 0, 0]

# Autonomous control (from the AI computer over /Autonomous_to_main) is only
# used while the AutoMotionButton is held AND the last command is fresh. This
# prevents a stale or lost link from continuing to drive the thrusters.
AUTONOMY_ENABLED = True
AUTONOMOUS_COMMAND_TIMEOUT_S = 0.5


class Main(QThread):
    """
    This script is the main thread of the application.
    It initializes the ROS2 node, sets up publishers and subscribers, 
    and contains the main loop that processes data and communicates with other nodes.
    This class also defines signals for GUI updates and handles the logic for controlling
    the ROV based on joystick input and sensor feedback.
    """
    
    # GUI Signals
    """
        signals and slots are used here so that certain signals activate certains slots.
        slots are just some functions(methods) that react to specific signals.
        some communication node signals need to have their slots in the gui and vice versa.
        example : self.main_thread.DCV_Signals.connect(self.DCVs_handler) 
        means the signal is in the main thread and the slot (dcv handler) is in the gui
        """
    motors_signal=pyqtSignal(TempFeedback)
    DCV_Signals = pyqtSignal(int)
    BnoSignal = pyqtSignal(Bno)
    reverse_button_signal = pyqtSignal()
    FloatDataRecieved = pyqtSignal()
    FloatSendAgainSignal = pyqtSignal()
    FloatConnectionTestSignal = pyqtSignal(str)
    maxSpeedSignal = pyqtSignal(str)
    
    def __init__(self):
        super(Main, self).__init__()  

        # Avoid crashing if another component has already initialized rclpy.
        try:
            rclpy.init()
        except RuntimeError as exc:
            if "Context.init() must only be called once" not in str(exc):
                raise

        self.main_node = main_node(self)

        self.ros_thread = threading.Thread(
            target=rclpy.spin,
            args=(self.main_node,),
            daemon=True
        )
        self.ros_thread.start()

        self.bno_msg = Bno()

        #BUFFERS AND PLACEHOLDERS
        self.raspberry_msg = Raspberry()

        self.raspberry_msg.control_data =[0,0,0,0,0,0,0,0,0]
        self.raspberry_msg_buffer =[0,0,0,0,0,0,0,0,0]

        self.joy_buttons = 0
        self.joy_axis = [0,0,0,0,0,0]
        self.Autonomous_axis = Vector2()
        self.Autonomous_recv_time = 0.0
        self.joy_max_speed = 40

        #STABILITY SYSTEM AND MOTION
        self.motion = Motion()
        self.initial_pitch_angle =0
        #get rv , store there variables
        self.control_yaw   = PID(0,yawPid_para[0] , yawPid_para[1], yawPid_para[2])  
        self.control_pitch = PID(0,pitchPid_para[0] , pitchPid_para[1], pitchPid_para[2])
        self.control_roll = PID(0, rollPid_para[0], rollPid_para[1], rollPid_para[2])

        self.pid_yaw = 0
        self.pid_pitch = 0
        self.pid_roll = 0
        self.Feedback = TempFeedback()
        
        self.imu_setpoint_flag = False

        self.ReversedButton = 1
        self.AutoMotionButton = 0
        self.ControlButton = 0
        self.FloatData = 0
        self._motors_killed = False

        self._running = True

        self.q_setpoint = [0,0,0,0]
        self.q_current = self.get_quat_readings()
        self.check = 0


    def stop(self):
        self._running = False
        self.quit()
        self.wait()

        # After worker loop exits, it is safe to destroy ROS entities.
        try:
            if hasattr(self, "main_node") and self.main_node is not None:
                self.main_node.destroy_node()
        except Exception:
            pass

        # Shutdown may already be triggered elsewhere during app exit.
        try:
            rclpy.shutdown()
        except RuntimeError:
            pass

        if self.ros_thread.is_alive():
            self.ros_thread.join(timeout=1.0)

    def run(self):  #should be edited with the pid quat values
        while self._running:
            ##################### GUI Signals #####################
            try:
                self.main_node.publish_to_3dmodel()
            except Exception as exc:
                # Happens during shutdown if publisher destruction starts first.
                msg = str(exc)
                if (
                    "InvalidHandle" in type(exc).__name__
                    or "destruction was requested" in msg
                    or "context is invalid" in msg
                ):
                    break
                raise
            self.BnoSignal.emit(self.bno_msg)
            self.motors_signal.emit(self.Feedback)
            #######################################################

            self.pid_yaw = self.control_yaw.pid_control#new_pid will take the error msg(
            self.joy_axis[2], self.bno_msg.yaw, self.joy_max_speed)
            self.pid_pitch = self.control_pitch.pid_control(
                self.joy_axis[1], self.bno_msg.pitch, self.joy_max_speed
            )
            self.pid_roll = self.control_roll.pid_control(
                self.joy_axis[2], self.bno_msg.roll, self.joy_max_speed
            )

            if ((abs(self.bno_msg.pitch-self.initial_pitch_angle)>30) and
                (abs(self.bno_msg.pitch-self.initial_pitch_angle)<330)):
                self.pid_yaw = 0
            # if ((abs(self.bno_msg.pitch-self.initial_pitch_angle)>30) and
            #     (abs(self.bno_msg.pitch-self.initial_pitch_angle)<330)):
            #     self.pid_yaw = 0
                

            thruster_speeds = self._compute_thruster_speeds()

            for i in range(8):
                self.raspberry_msg.control_data[i] = int(thruster_speeds[i])
            self.raspberry_msg.control_data[8] = self.joy_buttons

            try:
                self.main_node.publish_to_ROV()
            except Exception as exc:
                msg = str(exc)
                if (
                    "InvalidHandle" in type(exc).__name__
                    or "destruction was requested" in msg
                    or "context is invalid" in msg
                ):
                    break
                raise
            time.sleep(0.01)


    def publish_to_float(self, msg):
        self.FloatData = msg
        self.main_node.publish_to_float(self.FloatData)

    def _compute_thruster_speeds(self):
        """Choose between manual and autonomous thrust, with safety gates.

        Priority: emergency-neutral latch > autonomous (button held + fresh
        command) > manual joystick.
        """
        if self._motors_killed:
            return [0, 0, 0, 0, 0, 0, 0, 0]

        autonomous_active = AUTONOMY_ENABLED and self.AutoMotionButton == 1
        if autonomous_active:
            command_age = time.time() - self.Autonomous_recv_time
            if command_age <= AUTONOMOUS_COMMAND_TIMEOUT_S:
                speeds, _gripper_state = self.motion.auto_motion(
                    self.Autonomous_axis,
                    self.joy_max_speed,
                    self.pid_yaw,
                    self.pid_pitch,
                    self.pid_roll,
                )
                return list(speeds)
            # Button held but no fresh autonomous command: hold neutral.
            return [0, 0, 0, 0, 0, 0, 0, 0]

        return self.motion.manual_motion(
            [x/100 for x in self.joy_axis],
            self.joy_max_speed,
            self.pid_yaw,
            self.pid_pitch,
            self.pid_roll,
            self.ReversedButton,
        )

    def kill_motors(self):
        """Toggle the emergency-neutral latch.

        When engaged, every control cycle commands zero thrust until the button
        is pressed again. This is a software stop; a hardware kill path is still
        required on the ROV.
        """
        self._motors_killed = not self._motors_killed
        if self._motors_killed:
            print("Killing motors: commanding neutral")
            for i in range(8):
                self.raspberry_msg.control_data[i] = 0
            self.raspberry_msg.control_data[8] = self.joy_buttons
            try:
                self.main_node.publish_to_ROV()
            except Exception:
                pass
        else:
            print("Motors re-enabled")
        


class main_node(Node):
    def __init__(self, main : Main):
        super().__init__("main_node")
        self.get_logger().info("Main Node has been started")

        self.main = main

        # publishers
        self.publisher_to_rov = self.create_publisher(
            Raspberry,             
            "/main_to_pico",
            10
        )
        self.publisher_to_3dmodel = self.create_publisher(
            Bno,
            "/draven_to_3dmodel",
            10
        )

        self.publisher_to_float = self.create_publisher(
            UInt16,
            "/station_to_float",
            10
        )

        # subscribers
        self.Joystick_subscriber = self.create_subscription(
            JoyRead,
            "/joystick_to_main",
            self.Joystick_callback,
            10
        )

        self.BNO_subscriber = self.create_subscription(
            Bno,
            "/BNO_to_main",
            self.BNO_callback,
            10
        )

        self.Autonomous_subscriber = self.create_subscription(
            Vector2,
            "/Autonomous_to_main",
            self.Autonomous_callback,
            10
        )

        self.ROV_feedback_subscriber = self.create_subscription(
            TempFeedback,
            "/ROV_feedback_to_station",
            self.ROV_feedback_callback,
            10
        )

        self.StationSubscriber = self.create_subscription(
            UInt16,
            "/float_to_station",
            self.float2station_callback,
            10
        )

    
    def yaw_pid_dynamic_tuning(self):
        self.main.control_yaw.kp = yawPid_para[0] * self.main.ControlButton
        self.main.control_yaw.ki = yawPid_para[1] * self.main.ControlButton
        self.main.control_yaw.kd = yawPid_para[2] * self.main.ControlButton

    def pitch_pid_dynamic_tuning(self):
        self.main.control_pitch.kp = pitchPid_para[0] * self.main.ControlButton
        self.main.control_pitch.ki = pitchPid_para[1] * self.main.ControlButton
        self.main.control_pitch.kd = pitchPid_para[2] * self.main.ControlButton

    def roll_pid_dynamic_tuning(self):
        self.main.control_roll.kp = rollPid_para[0] * self.main.ControlButton
        self.main.control_roll.ki = rollPid_para[1] * self.main.ControlButton
        self.main.control_roll.kd = rollPid_para[2] * self.main.ControlButton

    def Joystick_callback(self, msg : JoyRead):
        self.main.joy_buttons = msg.buttons
        self.main.joy_axis = msg.axis 
        self.main.joy_max_speed = msg.max_speed

        self.main.ControlButton    = ((self.main.joy_buttons >> 4) & 1)
        self.main.AutoMotionButton = ((self.main.joy_buttons >> 5) & 1)
        self.main.ReversedButton   = ((self.main.joy_buttons >> 8) & 1)*-2 +1
                        
        self.main.DCV_Signals.emit(self.main.joy_buttons)
        self.main.maxSpeedSignal.emit(str(self.main.joy_max_speed))


    def BNO_callback(self, msg : Bno):

        self.q_current[0] = msg.w
        self.q_current[1] = msg.x
        self.q_current[2] = msg.y
        self.q_current[3] = msg.z

        for i in self.main.joy_axis:
            # none is 0
            if i != 0:
               self.check+=5
        if self.check == 5:
            self.q_setpoint = self.q_current
        
        else:
            self.yaw_pid_dynamic_tuning()
            self.pitch_pid_dynamic_tuning()
            self.roll_pid_dynamic_tuning()
            # self.main.initial_pitch_angle = self.main.bno_msg.pitch
            self.get_rv(self.q_cur, self.q_setpoint)
            self.update()
            self.q_setpoint = self.q_current
            

        # if not self.main.imu_setpoint_flag:
        #     self.main.control_yaw.pid_intialzie(self.main.bno_msg.yaw)
        #     self.main.control_pitch.pid_intialzie(self.main.bno_msg.pitch)
        #     self.main.imu_setpoint_flag = True
        #     self.get_logger().info(f"Setpoint pitch = {self.main.bno_msg.pitch}")
        # else:
        #     self.yaw_pid_dynamic_tuning()
        #     self.pitch_pid_dynamic_tuning()
        #     self.roll_pid_dynamic_tuning()
        #     # self.main.initial_pitch_angle = self.main.bno_msg.pitch
            # self.get_logger().info(f"Setpoint yaw = {self.main.bno_msg.yaw}")
            # self.get_logger().info(f"Setpoint pitch = {self.main.bno_msg.pitch}")
            # self.get_logger().info(f"Setpoint roll = {self.main.bno_msg.roll}")

    def Autonomous_callback(self, msg : Vector2):
        self.main.Autonomous_axis = msg
        self.main.Autonomous_recv_time = time.time()

    def ROV_feedback_callback(self, msg : TempFeedback):
        self.main.Feedback = msg

    def float2station_callback(self, data: UInt16):
        if self.main.FloatData == 1:
            df = pd.DataFrame({
                "Pressure": data.readings[:16],
                "Time": data.readings[16:]
            })
            df.to_csv('FloatGraph.csv', index=False)
            self.main.FloatDataRecieved.emit()

        elif self.main.FloatData == 2:
            df = pd.DataFrame({
                "Pressure": data.readings[:16],
                "Time": data.readings[16:]
            })
            df.to_csv('FloatGraph.csv', index=False)
            self.main.FloatSendAgainSignal.emit()

        elif self.main.FloatData == 3:
            self.main.FloatConnectionTestSignal.emit(str(data.readings[0]))

    def check_buffer(self):
        for i in range(9):
            if self.main.raspberry_msg.control_data[i] != self.main.raspberry_msg_buffer[i]:
                return True
        return False

    def publish_to_ROV(self):
        if self.check_buffer():
            # self.main.raspberry_msg = fix_motors(self.main.raspberry_msg)
            self.publisher_to_rov.publish(self.main.raspberry_msg)
            for i in range(9):
                self.main.raspberry_msg_buffer[i] = self.main.raspberry_msg.control_data[i]

    def publish_to_3dmodel(self):
        self.publisher_to_3dmodel.publish(self.main.bno_msg)

    def publish_to_float(self, msg):
        self.main.FloatData = msg
        self.publisher_to_float.publish(self.main.FloatData)

