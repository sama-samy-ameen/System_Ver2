import time
class PID():
   
    prev_error= 0
    prevmeasurment= 0
    proportional= 0
    integral= 0
    derivative= 0
    p_term= 0
    i_term= 0
    d_term= 0
    i_max= 100
    i_min= -100
    d_max = 50
    d_min = -50
    pid_out= 0
    prev= 0
    tau= 0.02
    T= 0.05

    timeZero = time.time()

    def __init__(self,Setpoint, kp, ki, kd):

        self.Setpoint = Setpoint
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.i_before = 0

    def pid_intialzie(self,Setpoint):

         self.Setpoint = Setpoint

    def __repr__(self):
        return f"{self.kp ,self.ki,self.kd }"

    def error_calculation(self):

            if(self.measurment > 180):
                yaw_l=self.measurment
                yaw_r=self.measurment-360
                error1=self.Setpoint-yaw_r
                error2=self.Setpoint-yaw_l
                
                if(abs(error1) <= abs(error2)):
                    self.error = error1
                    
                else:
                    self.error = error2
                    
            else:
                self.error = self.Setpoint - self.measurment
                if self.error > 180:
                    self.error-=360

    def inertia_handeler(self):

        if(time.time() - self.timeZero < 0.5):
            self.Setpoint = self.measurment
            return(0)
            
    def shortest_error(self):
        
        if self.error < -180 :
            self.error = 360 + self.error
        elif self.error > 180 :
            self.error = 360 - self.error  

    def proportional_calculation(self):

        self.p_term = self.kp * self.error

    
    def integral_calculation(self):

        self.i_term = self.integral + (0.5 * self.ki * self.T * (self.error+self.prev_error))
        self.i_before = self.i_term
        

        if(self.i_term > self.i_max):     #handling the maximum integral term
            self.i_term = self.i_max
        

        if(self.i_term < self.i_min):
            self.i_term = self.i_min

        if(self.error > 0 and self.i_term > 0):
            flag1 = 1
        elif(self.error < 0 and self.i_term < 0):
            flag1 = 1
        else :
            flag1 = 0
        
        if(self.i_term != self.i_before):
            flag2 = 1
        else :
            flag2 = 0
        
        if(flag1 and flag2):
            self.prev_error = 0            

        

            

    def differential_calculation(self):

        self.d_term = -(2.0 * self.kd * (self.measurment - self.prevmeasurment) + (2*self.tau-self.T) * self.d_term) / (2*self.tau+self.T)

    def pid_discrete_calculations(self):

        self.proportional_calculation()

        self.integral_calculation()

        self.differential_calculation()


        self.pid_out = self.p_term + self.i_term + self.d_term

        #print(f"P : {self.p_term} , I: {self.i_term} , D: {self.d_term}" )
        
        if(self.pid_out > self.max_speed):
            self.pid_out = self.max_speed

        if(self.pid_out < -self.max_speed) :
            self.pid_out = -self.max_speed 

        #print(self.pid_out)

    def storing_prev_error_and_prev_measurment(self):

            self.prev_error = self.error
            self.prevmeasurment = self.measurment


    def pid_control (self,axis,measurment,max_speed):       ## recieve the axis to On OR off the PID
                                                            ##if on return pid_out 
                                                            ##else update the setpoint by measurment
        self.measurment = measurment
        self.max_speed = max_speed
        # print(self.Setpoint)
        if(axis == 0):

            self.inertia_handeler()

            self.error_calculation()

            #self.shortest_error()

            self.pid_discrete_calculations()

            self.storing_prev_error_and_prev_measurment()
            # print(self.kp,self.ki)
            
            return(self.pid_out)

        else :
            self.Setpoint = measurment
            self.timeZero = time.time()
            return(0)

            
