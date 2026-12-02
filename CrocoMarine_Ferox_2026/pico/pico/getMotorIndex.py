import serial
import struct
import time

ser = serial.Serial(
    port='/dev/serial/by-id/usb-Raspberry_Pi_Pico_DE6229121F832735-if00',
    baudrate=115200,
    timeout=1,
    # write_timeout=1 
)

time.sleep(2) 

def send_to_pico(control):

    try:
        payload = struct.pack('<9h', *control)

        packet = b'\xAA' + payload + b'\x55'
        ser.write(packet)
        ser.flush()

        print("Sent:", control)

    except serial.SerialException as e:
        print("Serial error:", e)


indicies = [-1]*8
zero = [0]*9

motors = ["TFR","TFL","TBR","TBL","BFR","BFL","BBR","BBL"]

i = 0 
while i < 8:
    print(f"Test for motor {i+1}, ({motors[i]})\n")
    
    message = zero.copy()
    message[i] = 70
    
    send_to_pico(message)
    time.sleep(1)
    send_to_pico(zero)
    
    user_input = input("Motor that started is: ").upper()
    
    if(user_input in motors):
        index = motors.index(user_input)
        indicies[i] = index
        i += 1
    else:
        print("Try again\n")

print(f"New indicies are {indicies}")