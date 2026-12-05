#!/usr/bin/env python3
import os
from PyQt5 import uic
from PyQt5.QtWidgets import QApplication, QMainWindow ,QFileDialog, QShortcut, QSpacerItem, QSizePolicy, QVBoxLayout
from PyQt5.QtCore import QTimer, QTime, QSize, Qt
from PyQt5.QtGui import QKeySequence
import pandas as pd
from main.main_node import Main
from main.main_node import yawPid_para, pitchPid_para, rollPid_para
from custom_interfaces.msg import Bno
import logo_rc as logo_rc
import ferox_bg_rc as ferox_bg_rc
import sys


#Embed Rviz 3d Model for ferox into the GUI.
# os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
# if os.environ.get("QT_QPA_PLATFORM") == "xcb" and os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland":
#     os.environ["XDG_SESSION_TYPE"] = "x11"

# try:
#     from gui.rviz_model import RVizWidget
#     RVIZ_EMBED_OK = True
# except Exception:
#     try:
#         from rviz_model import RVizWidget
#         RVIZ_EMBED_OK = True
#     except Exception as e:
#         RVIZ_EMBED_OK = False
#         RVIZ_EMBED_ERR = e
#         RVizWidget = None

# PATH = os.path.dirname(os.path.realpath(__file__))  
# print(PATH)

class Gui(QMainWindow ):
    def __init__(self, parent=None):

        super(Gui, self).__init__(parent)
        self.script_dir = os.path.abspath(os.path.dirname(__file__))
        
        self.gui_path = os.path.join(self.script_dir, 'ferox_ui.ui')        
        #use ui compiler to load ui file into gui.py
        uic.loadUi(self.gui_path, self)

        

        self.Model_3d_dir = os.path.abspath(os.path.dirname(__file__))
        self.Model_3d_path = os.path.join(self.Model_3d_dir, 'live_viewer.rviz')
        
        """
        The gui uses this class as its main ROS communication node and its main thread , we make gui run in parallel
        with the communication updates coming from it
        """
        self.main_thread = Main()

        self.bno_msg = Bno()
        self.joystickButtonReadings = 0
        self.sys = 0
        self.gyro = 0

        #SIGNAL-SLOT CONNECTIONS
        """
        signals and slots are used here so that certain signals activate certains slots.
        slots are just some functions(methods) that react to specific signals.
        some communication node signals need to have their slots in the gui and vice versa.
        example : self.main_thread.DCV_Signals.connect(self.DCVs_handler) 
        means the signal is in the main thread and the slot (dcv handler) is in the gui
        """
        self.main_thread.maxSpeedSignal.connect(self.MaxSpeedLabel.setText) 
        self.main_thread.BnoSignal.connect(self.ControlHandler)
        self.main_thread.DCV_Signals.connect(self.DCVs_handler) 
        self.main_thread.motors_signal.connect(self.Feedback_handler) 
        
        #FULL TRIAL TIMER
        self.trial_timer = QTimer(self)
        self.trial_timer.timeout.connect(self.update_trialTimer)
        self.trial_elapsed_time = 0
        self.missionElapsedTimeDict = {}
        self.mission_elapsed_time = 0
        self.extra_time = 0
        self.startTrial.clicked.connect(self.start_trialTimer) 
        self.resetTrial.clicked.connect(self.reset_trialTimer)
        self.stopTrial.clicked.connect(self.stop_trialTimer)
        self.mission_timer = QTimer(self)
        self.mission_timer.timeout.connect(self.update_mission_timer)
        self.trial_timer_shortcut = QShortcut(QKeySequence(Qt.Key_T), self)#start or stop timer from letter T in keyboard
        self.trial_timer_shortcut.activated.connect(self.toggle_trial_timer)
        self.BackTButton.clicked.connect(lambda: self.debuggingStackedWidget.setCurrentIndex(2))
        self.BackCButton.clicked.connect(lambda: self.debuggingStackedWidget.setCurrentIndex(2))
        self.killMotorsButton.clicked.connect(self.main_thread.kill_motors)
        """
        this list contains the options of a drop down menu that is used to select a mission and output its 
        details (labels or needed buttons) in the missionStackedWidget bottom right in the gui
        a stacked widget is a widget that has multi pages where each page can contain totally different things
        """
        self.mission_list = ["      Select Mission", "1st Mission", "2nd Mission", "3rd Mission", "Pressure Sensor"] 
        self.missionComboBox.addItems(self.mission_list) 
        self.item ="                                      Select Mission"#we are just lazy to make the word center aligned so we added a space before it
        self.missionComboBox.setCurrentText(self.item)
        self.initial_trial_time = "20:00"
        self.TrialTimerLCD.display(self.initial_trial_time)
        self.initial_mission_time = "5:00"
        #SINGLE MISSION TIMER
        self.missionComboBox.currentIndexChanged.connect(self.change_mission)
        #STABILITY SYSTEM SIGNALS
        self.cancelYaw.clicked.connect(self.cancel_yaw_control) 
        self.returnYaw.clicked.connect(self.return_yaw)
        self.cancelPitch.clicked.connect(self.cancel_pitch_control)
        self.returnPitch.clicked.connect(self.return_pitch)
        self.cancelRoll.clicked.connect(self.cancel_roll_control)
        self.returnRoll.clicked.connect(self.return_roll)
        #STABILITY SYSTEM FLAGS
        self.yawFlag = False 
        self.yawFlag2 = True
        self.pitchFlag = False
        self.pitchFlag2 = True
        self.rollFlag = False
        self.rollFlag2 = True
        self.firstMissonEntry = True
        self.FloatProcessFlag=True
        self.depthReturnButton.clicked.connect(self.show_main_page)
        self.thrustersButton.clicked.connect(self.show_thrusters_debug_page)
        self.controlButton.clicked.connect(self.show_control_debug_page)
        self.BackTButton.clicked.connect(self.show_debug_home_page)
        self.BackCButton.clicked.connect(self.show_debug_home_page)
        #3D MODEL ACTION
        # if RVIZ_EMBED_OK and os.path.exists(self.Model_3d_path):
        #      self.rviz_widget = RVizWidget(self.Model_3d_path) #put your own path from model_config (not relative path)
        #      rviz_layout = QVBoxLayout()  # Create a QVBoxLayout for rvizFrame
        #      self.rvizFrame.setLayout(rviz_layout)  # Set the QVBoxLayout as the layout for rvizFrame
        #      spacer = QSpacerItem(20, 5, QSizePolicy.Minimum, QSizePolicy.Fixed)
        #      rviz_layout.addItem(spacer)
        #      rviz_layout.addWidget(self.rviz_widget, alignment=Qt.AlignTop)
        #      self.rviz_widget.setMaximumSize(QSize(400,400))
        #      self.rviz_widget.setMinimumSize(QSize(400,400))
        # else:
        #     #Allow the rest of the GUI to run even when RViz is unavailable.
        #     self.rvizFrame.setVisible(False)
        self.rvizFrame.setVisible(False)
        #DYNAMIC TUNING
        self.yaw_kp_slider.setMaximum(2000) 
        self.yaw_ki_slider.setMaximum(2000)
        self.yaw_kd_slider.setMaximum(2000)
        self.pitch_kp_slider.setMaximum(2000)
        self.pitch_ki_slider.setMaximum(2000)
        self.pitch_kd_slider.setMaximum(2000)
        self.roll_kp_slider.setMaximum(2000)
        self.roll_ki_slider.setMaximum(2000)
        self.roll_kd_slider.setMaximum(2000)
        self.yaw_kp_slider.setSingleStep(1) 
        self.yaw_ki_slider.setSingleStep(1)
        self.yaw_kd_slider.setSingleStep(1)
        self.pitch_kp_slider.setSingleStep(1)
        self.pitch_ki_slider.setSingleStep(1)
        self.pitch_kd_slider.setSingleStep(1)
        self.roll_kd_slider.setMaximum(2000)
        self.roll_kp_slider.setSingleStep(1)
        self.roll_ki_slider.setSingleStep(1)
        self.roll_kd_slider.setSingleStep(1)
        self.yaw_kp_slider.valueChanged.connect(lambda value: self.yaw_update_kp (value)) 
        self.yaw_kp_slider.setValue(round(yawPid_para[0]*100))
        self.yaw_ki_slider.valueChanged.connect(lambda value: self.yaw_update_ki (value))
        self.yaw_ki_slider.setValue(round(yawPid_para[1]*100))
        self.yaw_kd_slider.valueChanged.connect(lambda value: self.yaw_update_kd (value))
        self.yaw_kd_slider.setValue(round(yawPid_para[2]*100))
        self.pitch_kp_slider.valueChanged.connect(lambda value: self.pitch_update_kp (value))
        self.pitch_kp_slider.setValue(round(pitchPid_para[0]*100))
        self.pitch_ki_slider.valueChanged.connect(lambda value: self.pitch_update_ki (value))
        self.pitch_ki_slider.setValue(round(pitchPid_para[1]*100))
        self.pitch_kd_slider.valueChanged.connect(lambda value: self.pitch_update_kd (value))
        self.pitch_kd_slider.setValue(round(pitchPid_para[2]*100))
        self.roll_kp_slider.valueChanged.connect(lambda value: self.roll_update_kp (value))
        self.roll_kp_slider.setValue(round(rollPid_para[0]*100))
        self.roll_ki_slider.valueChanged.connect(lambda value: self.roll_update_ki (value))
        self.roll_ki_slider.setValue(round(rollPid_para[1]*100))
        self.roll_kd_slider.valueChanged.connect(lambda value: self.roll_update_kd (value))
        self.roll_kd_slider.setValue(round(rollPid_para[2]*100))

        #STARTING THREAD
        self.main_thread.start()

    def show_main_page(self):
        self.allStackedWidget.setCurrentIndex(1)

    def show_depth_page(self):
        self.allStackedWidget.setCurrentIndex(2)

    def show_thrusters_debug_page(self):
        self.debuggingStackedWidget.setCurrentIndex(0)

    def show_control_debug_page(self):
        self.debuggingStackedWidget.setCurrentIndex(1)

    def show_debug_home_page(self):
        self.debuggingStackedWidget.setCurrentIndex(3)
#this function was used to select from your device a csv file containing data using qfiledialog , pandas and matplot lib to plot the data
    # def draw_fish_graph(self):
    #     options = QFileDialog.Options()
    #     file_dialog = QFileDialog() 
    #     file_path, _ = file_dialog.getOpenFileName(self, "Select a file", "", "All Files (*);;Text Files (*.txt)", options=options)
    #     #file dialogue is used to choose a certain file from your device to operate with
    #     if file_path:
    #         self.sc.axes.clear()
    #         df = pd.read_csv(file_path) 
    #         self.sc.axes.plot(df.iloc[:, 0], df.iloc[:, 1], label = "reciever 1") 
    #         self.sc.axes.plot(df.iloc[:, 0], df.iloc[:, 2], label = "reciever 2")
    #         self.sc.axes.plot(df.iloc[:, 0], df.iloc[:, 3], label = "reciever 3")
    #         self.sc.axes.legend(loc="lower center", fontsize=10, ncol=3) 
    #         self.sc.draw() 
    def DCVs_handler(self, data):  # responds to joystick buttons and shows different indications in bottom centered labels
        self.joystickButtonReadings = data
        # CSS definitions
        FONT = "font: 63 28pt 'URW Bookman';"
        R = "border-radius: 20px;"
        CSS = {
            'off': f"{FONT} background-color: rgba(181, 195, 199, 93); color:white; {R}",
            'on': f"{FONT} background-color: rgb(181, 195, 199); {R}",
            'auto': f"{FONT} background-color: rgb(73, 132, 102); color: rgb(181, 195, 199); {R}",
            'manual': f"{FONT} background-color: rgb(181, 195, 199); {R}",
            'rev': f"{FONT} background-color: rgb(73, 132, 102); color: rgb(181, 195, 199); {R}",
            'normal': f"{FONT} background-color: rgb(181, 195, 199); {R}",
            'led_on': f"{FONT} background-color: rgb(255, 255, 255); border-radius: 40px; color: white; border: 4px solid #006400;",
            'led_off': f"{FONT} background-color: rgba(255, 255, 255, 0.1); border-radius: 40px; border: 4px solid #006400;",
        }   
        b = lambda bit: (self.joystickButtonReadings >> bit) & 1
        #b checks if a certain bit is set
        # Jaw & Fang grippers
        self.BLG.setStyleSheet(CSS['on' if b(0) else 'off'])
        self.FRG.setStyleSheet(CSS['on' if b(1) else 'off'])
        #(Quadraginta)
        closed, r, l = b(2), b(9), b(10)
        suffix = ""
        if l:
            suffix = "\nL"
        elif r:
            suffix = "\nR"
        self.QuadragintaLabel.setText(f"TORQUE{suffix}")
        self.QuadragintaLabel.setStyleSheet(CSS['on' if closed else 'off'])    
        #(Torque Bite)
        closed, angled = b(3), b(11)
        suffix = "\n45°" if angled else ""
        self.TorqueBiteLabel.setText(f"QUAD{suffix}")
        self.TorqueBiteLabel.setStyleSheet(CSS['on' if closed else 'off'])        
        # Operation mode
        self.OperationModeLabel.setText("Auto" if b(5) else "Manual")
        self.OperationModeLabel.setStyleSheet(CSS['auto' if b(5) else 'manual'])
        # Motion direction
        is_rev = b(8)
        self.MotionDirectionLabel.setText("REV" if is_rev else "Normal")
        self.MotionDirectionLabel.setStyleSheet(CSS['rev' if is_rev else 'normal'])
        self.MaxSpeedLabel.setStyleSheet(CSS['rev' if is_rev else 'normal'])
        # LED
        self.LEDLabel.setStyleSheet(CSS['led_on' if b(12) else 'led_off'])

    def Feedback_handler(self ,data):#motor speeds and temperature sensor readings displayed
        #self.temp_label.setText(str(round(data.temperature,2)))
        self.pressureSensorReadingLabel.setText(str(round(data.pressure,2)))
        self.tfr_speed.display(data.motor_speeds[0])
        self.tfl_speed.display(data.motor_speeds[1])
        self.tbr_speed.display(data.motor_speeds[2])
        self.tbl_speed.display(data.motor_speeds[3])
        self.bfr_speed.display(data.motor_speeds[4])
        self.bfl_speed.display(data.motor_speeds[5])
        self.bbr_speed.display(data.motor_speeds[6])
        self.bbl_speed.display(data.motor_speeds[7])

   
    def start_trialTimer(self):       
         if self.item == "Select Feature" and self.firstMissonEntry == True:      #To start the first mission automatically,will be updated when we know mission durations 
            self.item = "1st Mission"
            self.missionComboBox.setCurrentText(self.item)
            time_str = str(QTime(0, 1 , 0).addSecs(-self.mission_elapsed_time).toString("mm:ss"))
            self.missionTimerLCD.display(time_str)
         self.trial_timer.start(1000)
         self.start_missionTimer()

    def stop_trialTimer(self): 
        self.trial_timer.stop()
        self.stop_missionTimer()

    def toggle_trial_timer(self):
        if self.trial_timer.isActive():
            self.stop_trialTimer()
        else:
            self.start_trialTimer()

    def reset_trialTimer(self): 
        self.stop_trialTimer()
        self.trial_elapsed_time = 0
        self.TrialTimerLCD.display(str(QTime(0, 20, 0).toString("mm:ss")))
        self.mission_elapsed_time = 0
        self.extra_time = 0
        current_mission = self.missionComboBox.currentText()
        self.missionElapsedTimeDict[current_mission] = 0
        self.missionTimerLCD.setStyleSheet("color:white;")         
        #mission data is tuples of (mission time, page index in missionStackedWidget)                
        mission_data_list = [(0,3),(1, 3),(1, 2),(4, 1),(5, 0)]
        index = self.mission_list.index(current_mission)
        mission_data = mission_data_list[index]      
        self.MissionStackedWidget.setCurrentIndex(mission_data[1])
        time_str = str(QTime(0, mission_data[0], 0).addSecs(-self.mission_elapsed_time).toString("mm:ss"))
        self.missionTimerLCD.display(time_str)

    def closeEvent(self, event):
        # Ensure ROS thread is stopped when window closes.
        try:
            if hasattr(self, "main_thread") and self.main_thread is not None:
                self.main_thread.stop()
        except Exception:
            pass
        super(Gui, self).closeEvent(event)

    def update_trialTimer(self): 
        self.trial_elapsed_time += 1
        minute = self.trial_elapsed_time // 60
        second = self.trial_elapsed_time % 60
        elapsed = QTime(0, minute, second)
        time_str = str(QTime(0, 20, 0).addSecs(-self.trial_elapsed_time).toString("mm:ss"))
        self.TrialTimerLCD.display(time_str)
        if elapsed == QTime(0, 20, 0):
            self.stop_trialTimer()

    def start_missionTimer(self): 
        current_mission = self.missionComboBox.currentText()
        self.mission_timer.start(1000)
        if current_mission not in self.missionElapsedTimeDict:
            self.missionElapsedTimeDict[current_mission] = 0
            
    def stop_missionTimer(self): 
        self.mission_timer.stop()
    #Update mission timer function, when not selecting another mission, timer will go into negative
    def yaw_update_kp(self, value): 
        self.kp = value / 100   
        yawPid_para[0] = self.kp
        self.yaw_kp_label.setText(f"{self.kp:.2f}")

    def yaw_update_ki(self, value):
        self.ki = value / 100
        yawPid_para[1] = self.ki
        self.yaw_ki_label.setText(f"{self.ki:.2f}")
    
    def yaw_update_kd(self, value):
        self.kd = value / 100
        yawPid_para[2] = self.kd    
        self.yaw_kd_label.setText(f"{self.kd:.2f}")        
    
    def pitch_update_kp(self, value):  
        self.kp = value / 100
        pitchPid_para[0] = self.kp
        self.pitch_kp_label.setText(f"{self.kp:.2f}")
    
    def pitch_update_ki(self, value):
        self.ki = value / 100
        pitchPid_para[1] = self.ki
        self.pitch_ki_label.setText(f"{self.ki:.2f}")
    
    def pitch_update_kd(self, value):
        self.kd = value / 100
        pitchPid_para[2] = self.kd
        self.pitch_kd_label.setText(f"{self.kd:.2f}")

    def roll_update_kp(self, value):
        self.kp = value / 100
        rollPid_para[0] = self.kp
        self.roll_kp_label.setText(f"{self.kp:.2f}")

    def roll_update_ki(self, value):
        self.ki = value / 100
        rollPid_para[1] = self.ki
        self.roll_ki_label.setText(f"{self.ki:.2f}")

    def roll_update_kd(self, value):
        self.kd = value / 100
        rollPid_para[2] = self.kd
        self.roll_kd_label.setText(f"{self.kd:.2f}")

    def cancel_yaw_control(self): 
        if self.yawFlag2:
            if not self.yawFlag:
                self.temp_yaw_kp = self.yaw_kp_slider.value()
                self.temp_yaw_ki = self.yaw_ki_slider.value()
                self.temp_yaw_kd = self.yaw_kd_slider.value()
                self.yaw_update_kp(0)
                self.yaw_update_ki(0)
                self.yaw_update_kd(0)             
                self.yaw_kp_slider.setValue(0)
                self.yaw_ki_slider.setValue(0)
                self.yaw_kd_slider.setValue(0)       
                self.yawFlag2 = False
            elif self.yawFlag:
                self.yaw_update_kp(self.temp_yaw_kp)
                self.yaw_update_ki(self.temp_yaw_ki)
                self.yaw_update_kd(self.temp_yaw_kd)
                self.yaw_kp_slider.setValue(self.temp_yaw_kp)
                self.yaw_ki_slider.setValue(self.temp_yaw_ki)
                self.yaw_kd_slider.setValue(self.temp_yaw_kd)
    
    def cancel_pitch_control(self):  
        if self.pitchFlag2:
            if not self.pitchFlag:
                self.temp_pitch_kp = self.pitch_kp_slider.value()
                self.temp_pitch_ki = self.pitch_ki_slider.value()
                self.temp_pitch_kd = self.pitch_kd_slider.value()
                self.pitch_update_kp(0)
                self.pitch_update_ki(0)
                self.pitch_update_kd(0)
                self.pitch_kp_slider.setValue(0)
                self.pitch_ki_slider.setValue(0)
                self.pitch_kd_slider.setValue(0)
                self.pitchFlag2 = False
            elif self.pitchFlag:
                self.pitch_update_kp(self.temp_pitch_kp)
                self.pitch_update_ki(self.temp_pitch_ki)
                self.pitch_update_kd(self.temp_pitch_kd)
                self.pitch_kp_slider.setValue(self.temp_pitch_kp)
                self.pitch_ki_slider.setValue(self.temp_pitch_ki)
                self.pitch_kd_slider.setValue(self.temp_pitch_kd)

    def cancel_roll_control(self):
        if self.rollFlag2:
            if not self.rollFlag:
                self.temp_roll_kp = self.roll_kp_slider.value()
                self.temp_rollw_ki = self.roll_ki_slider.value()
                self.temp_roll_kd = self.roll_kd_slider.value()
                self.roll_update_kp(0)
                self.roll_update_ki(0)
                self.roll_update_kd(0)
                self.roll_kp_slider.setValue(0)
                self.roll_ki_slider.setValue(0)
                self.roll_kd_slider.setValue(0)
                self.rollFlag2 = False
            elif self.rollFlag:
                self.roll_update_kp(self.temp_roll_kp)
                self.roll_update_ki(self.temp_roll_ki)
                self.roll_update_kd(self.temp_roll_kd)
                self.roll_kp_slider.setValue(self.temp_roll_kp)
                self.roll_ki_slider.setValue(self.temp_roll_ki)
                self.roll_kd_slider.setValue(self.temp_roll_kd)

    def return_yaw(self):
        self.yawFlag = True
        self.yawFlag2 = True
        self.cancel_yaw_control()
        self.yawFlag = False
        self.yawFlag2 = True

    def return_pitch(self): 
        self.pitchFlag = True
        self.pitchFlag2 = True
        self.cancel_pitch_control()
        self.pitchFlag = False
        self.pitchFlag2 = True

    def return_roll(self):
        self.rollFlag = True
        self.rollFlag2 = True
        self.cancel_roll_control()
        self.rollFlag = False
        self.rollFlag2 = True

    def ControlHandler(self, data): 
        self.RollLabel.setText(str(data.roll))
        self.PitchLabel.setText(str(data.pitch))
        self.sys = data.calibration[0]
        self.magneto = data.calibration[3]
        # CSS definitions
        FONT_LARGE = "font: 63 28pt 'URW Bookman';"
        FONT_SMALL = "font: 63 25pt 'URW Bookman';"
        R = "border-radius: 20px;"
        CSS = {
            'green': f"{FONT_LARGE} background-color: rgb(73, 132, 102); color: rgb(181, 195, 199); {R}",
            'normal': f"{FONT_LARGE} background-color: rgba(181, 195, 199, 93); {R}",
            'red': f"{FONT_SMALL} background-color: rgb(239, 41, 41); color: rgb(181, 195, 199); {R}",
            'red_dim': f"{FONT_SMALL} background-color: rgba(239, 41, 41, 93); color: rgb(181, 195, 199); {R}",
                }
        self.ControlLabel.setText('Control')
        button_pressed = (self.joystickButtonReadings >> 4) & 1
        if (self.sys >= 2 and self.magneto >= 2):
            if button_pressed:               # Green : control is tmam        
                self.ControlLabel.setStyleSheet(CSS['green'])
            else:                # Normal : control is tmam but button is not pressed
                self.ControlLabel.setStyleSheet(CSS['normal'])
        elif (self.sys < 2 or self.gyro < 2):
            if button_pressed:                 # Red : control is not tmam and button is pressed
                self.ControlLabel.setStyleSheet(CSS['red'])
            else:             # Red with opacity : control is not tmam but button is not pressed                    
                self.ControlLabel.setStyleSheet(CSS['red_dim'])
            
    def update_mission_timer(self):
        current_mission = self.missionComboBox.currentText()
        if current_mission == "Select Feature":
            self.missionTimerLCD.setStyleSheet("color:white;")
            return
        mission_data_list = [(0, 3), (1, 3), (1, 2), (4, 1), (5, 0)]
        index = self.mission_list.index(current_mission)
        mission_data = mission_data_list[index]
        self.MissionStackedWidget.setCurrentIndex(mission_data[1])
        self.missionElapsedTimeDict[current_mission] = self.missionElapsedTimeDict.get(current_mission, 0) + 1
        self.extra_time = self.missionElapsedTimeDict.get(current_mission, 0) - (mission_data[0] * 60) - 1
        if self.missionElapsedTimeDict.get(current_mission, 0) < 0:
            self.missionElapsedTimeDict[current_mission] = 0
        if self.missionElapsedTimeDict.get(current_mission, 0) > mission_data[0] * 60:
            self.extra_time += 1
            time_str = str(QTime(0, 0, 0).addSecs(self.extra_time).toString("-m:ss"))
            self.missionTimerLCD.display(time_str)
            self.missionTimerLCD.setStyleSheet("color:red;")
        else:
            time_str = str(QTime(0, mission_data[0], 0).addSecs(
                -self.missionElapsedTimeDict.get(current_mission, 0)).toString("mm:ss"))
            self.missionTimerLCD.display(time_str)
            self.missionTimerLCD.setStyleSheet("color:white;")

    def change_mission(self):
        self.mission_elapsed_time = 0
        self.extra_time = 0
        self.firstMissonEntry = False
        missionComboBox = self.missionComboBox.currentText()
        #mission data is tuples of (mission time, page index)
        mission_data_list = [(0,3),(1, 3),(4, 2),(4, 1),(5, 0),]
        index = self.mission_list.index(missionComboBox)
        mission_data = mission_data_list[index]
        self.MissionStackedWidget.setCurrentIndex(mission_data[1])
        time_str = str(QTime(0, mission_data[0], 0).addSecs(-self.mission_elapsed_time).toString("mm:ss"))
        self.missionTimerLCD.display(time_str)
    
        
#if gui.py is ran directly        
if __name__ == "__main__":
    app = QApplication([])
    win = Gui()
    win.showNormal()
    sys.exit(app.exec())