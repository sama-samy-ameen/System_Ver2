#! /usr/bin/python3
import numpy
from custom_interfaces.msg import  Vector2
import numpy as np
class Motion():   

    def manual_motion(self, axis, max_speed, PID_YAW, PID_PITCH, PID_ROLL ,reverse = 1):     
        # we should add yaw_pid to rotate and pitch_pid to pithc     
        # print("yaw: "+str(PID_YAW))
        # print("Pitch:"+str(PID_PITCH))
        self.max_speed  = max_speed 
        self.forward    =  axis[0] * max_speed * reverse          #asigning axis readings to their functionalities
        self.rotate     =  axis[2] * max_speed + PID_YAW
        self.slide      =  axis[4] * max_speed * reverse
        self.pitch      =  axis[1] * max_speed * reverse + PID_PITCH
        self.up         =  axis[3] * max_speed 
        self.roll       =  0+ PID_ROLL #axis[5] * max_speed
        self.eight_motors_configuration(self.forward,self.up,self.rotate,self.pitch,self.slide,self.roll)
        # self.four_motors_configuration(self.forward,self.up,self.rotate,self.pitch,self.slide,self.roll)
        # self.six_motors_configuration(self.forward,self.up,self.rotate,self.pitch,self.slide,self.roll)
        # self.seven_motor_configuration(self.forward,self.up,self.rotate,self.pitch,self.slide,self.roll)
        
        return self.speeds

    
    def scaling_speeds(self):
        '''
        -we set the maximum and minimum values of speeds calculated from the equation into a list of 2 elements 
        -we get the greatest absolute value of the speeds calculated from the previous 2 element list
        -we check if the greatest absolute speed is greater than the maximum speed, if so we scale all speeds by a scaling factor
         so that the greatest speed on the thrusters be the desired high speed
        
        '''

        x=[abs(max(self.speeds)),abs(min(self.speeds))]
        
        if(max(x)>self.max_speed):
            scale = self.max_speed / max(x)             #calculating scaling value
            for i in range(len(self.speeds)):
                self.speeds[i]=round(self.speeds[i]*scale)      #rounding values to get integer outputs

        else:
            for i in range(len(self.speeds)):
                self.speeds[i]=round(self.speeds[i])        #rounding unscaled speeds
        for i in range(len(self.speeds)):
                if(self.speeds[i]>30):
                    self.speeds[i]=self.speeds[i]*(176/200)
        
        # self.speeds[6] *= 1.5
        # self.speeds[7] *= 1.5
        # self.BBR *= 1.1
        # self.BBL *= 1.1 

    def auto_motion(self,vector:Vector2, max_speed, PID_YAW , PID_PITCH, matrix= [0,0,0,0,0,0,0,0,0]):

        # print(vector.y, vector.x)

        self.max_speed  = max_speed
        self.auto_x_motion = (vector.x/100) * self.max_speed
        self.auto_y_motion = (vector.y/100) * self.max_speed
        self.auto_z_motion = (vector.z/100) * self.max_speed
        # print(vector.x)
        # print(vector.y)
        # print(vector.z)
        # print("omar")
        # print(self.auto_x_motion)
        # print(self.auto_y_motion)
        # print(self.auto_z_motion)
        self.forward    =  self.auto_y_motion         #asigning axis readings to their functionalities
        self.rotate     =  - PID_YAW
        self.slide      =  self.auto_x_motion
        self.pitch      =  + PID_PITCH
        self.up         =  self.auto_z_motion
        self.roll       =  0 #axis[5] * max_speed
        self.eight_motors_configuration(self.forward,self.up,self.rotate,self.pitch,self.slide,self.roll)
        # self.max_speed = 50
       
        # if self.auto_x_motion >0.25:
        #     self.auto_x_motion = (vector.x/100) * 150 
        #     self.max_speed = 150
        #     self.auto_y_motion = -15
        
        # go=15

        # if abs(self.auto_x_motion)>50:
        #    go=15
        # else:
        #    go=0   
        # if vector.y > 50:
        #     self.auto_y_motion = (vector.y/100) * max_speed * 0.5
        #     self.max_speed = 80
        #     PID_PITCH*=0.5
        #     PID_YAW*=0.5
        # elif  vector.y < -50:
        #    self.auto_y_motion = (vector.y/100) * self.max_speed * 0.6
        
        # else:
        #     self.max_speed = 80
        #     self.auto_y_motion = (vector.y/100) * max_speed

        
        
        # if self.auto_x_motion > 50:
        #     self.auto_y_motion-=15
        # self.centering_line_for_camera(matrix)

        # self.calculating_speeds(self.auto_y_motion,self.auto_z_motion,PID_YAW,PID_PITCH,self.auto_x_motion,0)

        return (self.speeds,  vector.gripper_state)

    def eight_motors_configuration(self,forward,up,rotate,pitch,slide,roll):
        
        '''
        -the upcoming equations take the axis input from the joystick
        -the equations is expected to calculate the speed to be set on each thruster
        -the output speeds should move the ROV in the desired type of motion
        -then we set the speeds into speeds array 
        '''
        # print(forward," ",up,"  ",slide)
        BFR = -(-forward - up - rotate + pitch - slide - roll) ##
        BFL =  -( forward + up - rotate - pitch - slide - roll) ##
        BBR =  -( forward - up + rotate - pitch - slide - roll)  ##
        BBL = (-forward + up + rotate + pitch - slide - roll)  ##
        TFR =  (-forward + up - rotate - pitch - slide + roll)  ##
        TFL =  -(-forward + up + rotate - pitch + slide - roll)  ##
        TBR =  (-forward - up - rotate - pitch + slide - roll)  ##
        TBL = -(-forward  - up - rotate + pitch + slide - roll)  ##

        self.speeds=[TFR,TFL,TBR,TBL,BFR,BFL,BBR,BBL]
         
        self.scaling_speeds()

    def four_motors_configuration(self, forward, up, rotate, pitch,slide,roll): # This configuration will make the ROV lose the ability to slide
        # inputs = np.array([forward, up, rotate, pitch, slide, roll])
        # max_index = np.argmax(np.abs(inputs))  
        # max_val = inputs[max_index]      
        # motion = np.where(inputs == max_val, inputs, 0)
        # forward, up, rotate, pitch, slide, roll = motion
        
        
        BFR = -(-forward - up - rotate + pitch - slide - roll) ##
        BFL =  0
        BBR =  0
        BBL = -(-forward + up + rotate + pitch - slide - roll)  ##
        TFR =  0
        TFL =  -(-forward + up + rotate - pitch + slide - roll)  ##
        TBR =  (-forward - up - rotate - pitch + slide - roll)  ##
        TBL = 0
        self.speeds=[TFR,TFL,TBR,TBL,BFR,BFL,BBR,BBL]
         
        self.scaling_speeds()
    
    def six_motors_configuration(self, forward, up, rotate, pitch,slide,roll):
        # inputs = np.array([forward, up, rotate, pitch, slide, roll])
        # max_index = np.argmax(np.abs(inputs))  
        # max_val = inputs[max_index]      
        # forward, up, rotate, pitch, slide, roll = np.where(inputs == max_val, inputs, 0)
        
        BFR = (-pitch + forward + rotate)
        BFL = -(-pitch + forward - rotate)
        BBR = 0
        BBL = 0
        TFR = -(forward - up + slide + rotate)
        TFL = (forward - up - slide - rotate)
        TBR = (- up + slide   -pitch)
        TBL = -(- up - slide   -pitch)
        
        self.speeds=[TFR,TFL,TBR,TBL,BFR,BFL,BBR,BBL]
         
        self.scaling_speeds()
        


    def seven_motor_configuration(self, forward, up, rotate, pitch,slide,roll):
                # inputs = np.array([forward, up, rotate, pitch, slide, roll])
        # max_index = np.argmax(np.abs(inputs))  
        # max_val = inputs[max_index]      
        # forward, up, rotate, pitch, slide, roll = np.where(inputs == max_val, inputs, 0)
        
        BFR = (-pitch + forward + rotate)
       
        BFL = -(-pitch + forward - rotate - slide)
        BBR = 0
        BBL = ( slide )
        TFR = -(forward - up + rotate)
        TFL = (forward - up- rotate - slide)
        TBR = (- up - pitch)
        TBL = -(- up - pitch - slide)
        
        self.speeds=[TFR,TFL,TBR,TBL,BFR,BFL,BBR,BBL]
         
        self.scaling_speeds()
        

    def centering_line_for_camera(self,_1D_matrix):
        
        _2D_matrix=self.convert_from_1D_to_2D_array(_1D_matrix,3,3)
        
        if (_2D_matrix[0][:] == (1,1,1)):
            self.auto_y_motion=0.25*self.max_speed

        elif(_2D_matrix[2][:] == (1,1,1)):
            self.auto_y_motion=-0.25*self.max_speed

        elif(_2D_matrix[:][0] == (1,1,1)):
            self.auto_x_motion=-0.25*self.max_speed

        elif(_2D_matrix[:][2] == (1,1,1)):
            self.auto_x_motion=0.25*self.max_speed


    def convert_from_1D_to_2D_array(self,original_arr,rows,cols):

        if rows*cols != len(original_arr):
            return []
            
        _2D_array = []

        for i in range(0, rows*cols, cols):
            _2D_array.append(original_arr[i:i+cols])
                    
        return _2D_array
