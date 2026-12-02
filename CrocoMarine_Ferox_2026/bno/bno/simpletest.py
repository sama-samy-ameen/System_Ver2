#! /usr/bin/python3
# Simple Adafruit BNO055 sensor reading example.  Will print the orientation
# and calibration data every second.
#
# Copyright (c) 2015 Adafruit Industries
# Author: Tony DiCola
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
import logging
import sys
import time
import json
import os
import rclpy


# from draven_control.msg import bno_msg
from bno.examples.Adafruit_BNO055 import BNO055

# pub=rospy.Publisher('/BNO_to_main',bno_msg , queue_size=10)

bno = BNO055.BNO055(serial_port='/dev/ttyUSB0')
# bno = BNO055.BNO055(serial_port='/dev/ttyUSB0', baudrate=57600)

path = os.getcwd()

CALIBRATION_FILE = 'calibrat.json'
CALIBRATION_FILE = '/home/abdelrhman/Desktop/Crocomarine/ROV-system2/src/bno/bno/examples/calibrat.json'

# Enable verbose debug logging if -v is passed as a parameter.
if len(sys.argv) == 2 and sys.argv[1].lower() == '-v':
    logging.basicConfig(level=logging.DEBUG)

# Initialize the BNO055 and stop if something went wrong.
if not bno.begin():
    raise RuntimeError('Failed to initialize BNO055! Is the sensor connected?')

# Print system status and self test result.
status, self_test, error = bno.get_system_status()
print('System status: {0}'.format(status))
print('Self test result (0x0F is normal): 0x{0:02X}'.format(self_test))
# Print out an error if system status is in error mode.
if status == 0x01:
    print('System error: {0}'.format(error))
    print('See datasheet section 4.3.59 for the meaning.')

# Print BNO055 software revision and other diagnostic data.
sw, bl, accel, mag, gyro = bno.get_revision()
print('Software version:   {0}'.format(sw))
print('Bootloader version: {0}'.format(bl))
print('Accelerometer ID:   0x{0:02X}'.format(accel))
print('Magnetometer ID:    0x{0:02X}'.format(mag))
print('Gyroscope ID:       0x{0:02X}\n'.format(gyro))
print('Reading BNO055 data, press Ctrl-C to quit...')


# msg = bno_msg()

with open(CALIBRATION_FILE, 'r') as cal_file:   #restoring calibration data from json file 
    cal_data = json.load(cal_file)

bno.set_calibration(cal_data)                   #set the calibration data into the meant register

# bno.set_mode(0X0B)                              #Switch to NDOF_FMC_OFF operation mode

def get_readings():
    return bno.read_euler()

def get_calibration():
    return bno.get_calibration_status()



if __name__ == "__main__":

    while(True):
        yaw, pitch, roll = get_readings()
        print(str(yaw))
