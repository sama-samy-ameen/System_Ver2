#! /usr/bin/python3

###########################################################################################
## This script is for connecting ps controller to the system and manipulate its output   ##
## to match our needs then creating a ROS node to periodically send commands to the main ##
## system node                                                                           ##
###########################################################################################

import pygame
from custom_interfaces.msg import JoyRead
import time
import json
import os

current_dir = os.path.dirname(os.path.abspath(__file__))

class Joystick():
    def __init__(self):
        self.msg_buffer = JoyRead()
        self.msg_buffer.buttons = 0
        self.msg_buffer.axis = [0,0,0,0,0]
        self.msg_buffer.max_speed = 40
        self.axis_buffer =True

        self.msg = JoyRead()
        self.msg.buttons = 0
        self.msg.axis = [0,0,0,0,0]
        self.msg.max_speed = 40

        pygame.init()

        
        json_path = os.path.join(current_dir, 'ps_keys.json')


        with open(json_path, 'r') as file:
            self.keys = json.load(file)

        self.L2 = 0
        self.R2 = 0

    def connect_controller(self):
        while True:
            try:
                self.joystick = pygame.joystick.Joystick(0)
                self.joystick.init()
                break

            except:
                print("Joystick Not Connected")
                time.sleep(1)

    def check_buffer(self):
        for i in range(len(self.msg.axis)):
            if self.msg.axis[i] != self.msg_buffer.axis[i]:
                return True
        if self.msg.buttons != self.msg_buffer.buttons:
            return True
        if self.msg.max_speed != self.msg_buffer.max_speed:
            return True
        return False
    
    
    

    def event_type_check(self):
        for event in pygame.event.get():                                              
            if event.type == pygame.JOYBUTTONDOWN :
                self.Buttons(event)
            if event.type == pygame.JOYAXISMOTION:
                self.Analogs(event)
            if event.type == pygame.JOYHATMOTION:
                self.d_Pad(event)
        

    def Buttons(self,event):
            ################# in 4 bits, 4 buttons are toggled when pressed and sent to arduino #################
            self.msg.buttons ^= ((event.button == self.keys['x'])        << 3)  
            self.msg.buttons ^= ((event.button == self.keys['square'])   << 0)  
            self.msg.buttons ^= ((event.button == self.keys['triangle']) << 2) 
            self.msg.buttons ^= ((event.button == self.keys['circle'])   << 1) 
            #####################################################################################################
            
            ################# in 4 bits, 4 buttons are toggled when pressed and sent to Caiman #################
            self.msg.buttons ^= ((event.button == self.keys['share'])   << 4) 
            self.msg.buttons ^= ((event.button == self.keys['options']) << 5) 
            self.msg.buttons ^= ((event.button == self.keys['L3'])      << 6)
            self.msg.buttons ^= ((event.button == self.keys['R3'])      << 7)

            self.msg.buttons ^= ((event.button == self.keys['PS'])      << 8)
            #####################################################################################################

            ######################### R1 and L1 use one variable to change speed taking range from 40 to 200 ##################
            self.msg.max_speed -= 20 * ((event.button == self.keys['L1']) and (self.msg.max_speed > 40))
            self.msg.max_speed += 20 * ((event.button == self.keys['R1']) and (self.msg.max_speed < 200))
            ###################################################################################################################
 

    def Analogs(self,event):
        axis = [0]*5
        ################# R2 and L2 axises are combined into one axis ####################### 
        if event.axis == self.keys['R2']:
            self.R2 = (event.value +1)/2

        if event.axis == self.keys['L2']:
            self.L2 = (event.value +1)/-2
            
        axis[0] = round(self.R2 + self.L2,2)

        ######################################################################################

        ############### right and left analogs manipulation ##################################
        axis[1]  =  round(self.joystick.get_axis(self.keys['RightAnalog_Up_Down_Axis']),2)
        axis[2]  =  -round( self.joystick.get_axis(self.keys['RightAnalog_Left_Right_Axis']),2)
        axis[3]  =  round(-self.joystick.get_axis(self.keys['LeftAnalog_Up_Down_Axis']),2)
        axis[4]  =  -round( self.joystick.get_axis(self.keys['LeftAnalog_Left_Right_Axis']),2)
        #######################################################################################

        for i in range(5):
            if abs(axis[i]) < 0.1:
                axis[i] = 0

        self.msg.axis = [int(x*100) for x in axis]
    
    def d_Pad(self, event):
        x, y = event.value 


        # Set left and right buttons only when pressed
        self.msg.buttons &= ~(1 << 9) 
        self.msg.buttons &= ~(1 << 10) 

        self.msg.buttons ^= ((x == self.keys['RightArrow']) << 10 ) 
        self.msg.buttons ^= ((x == self.keys['LeftArrow'])  << 9) 
        self.msg.buttons ^= ((y == self.keys['UpArrow'])    << 11)
        self.msg.buttons ^= ((y == self.keys['DownArrow'])  << 12)
