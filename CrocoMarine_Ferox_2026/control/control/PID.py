class PID:
    def __init__(self, kp, ki, kd, T=0.02, tau=0.02,
                 i_max=100.0, i_min=-100.0, d_max=50.0, d_min=-50.0):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.T = T            # sample period in seconds
        self.tau = tau        # derivative filter time constant
        self.i_max = i_max
        self.i_min = i_min
        self.d_max = d_max
        self.d_min = d_min
        self.reset()

    def reset(self):
        self.prev_error = 0.0
        self.integral = 0.0
        self.d_term = 0.0     # filter state (unclamped)

    def compute(self, error, max_out=None):
        # Proportional
        p_term = self.kp * error

        # Integral (trapezoidal), with anti-windup clamping
        self.integral += 0.5 * self.ki * self.T * (error + self.prev_error)
        self.integral = max(self.i_min, min(self.i_max, self.integral))

        # Derivative on error, Tustin-filtered
        d = (2.0 * self.kd * (error - self.prev_error)
             + (2.0 * self.tau - self.T) * self.d_term) / (2.0 * self.tau + self.T)
        self.d_term = d
        d_out = max(self.d_min, min(self.d_max, d))

        # Sum the terms
        output = p_term + self.integral + d_out

        # Optional output limit
        if max_out is not None:
            output = max(-max_out, min(max_out, output))

        self.prev_error = error
        return output

    def __repr__(self):
        return f"PID(kp={self.kp}, ki={self.ki}, kd={self.kd})"




""" 
Usage in main:

pid = PID(kp=1.0, ki=0.5, kd=0.05, T=0.02)

<<<<<<< HEAD
for error 

        #get rv , store there variables
        self.rotation_vectors = get_rv(self.q_current, self.q_setpoint)
        self.control_yaw   in [10.0, 8.0, 5.0, 2.0, 0.0]:
    out = pid.compute(error, max_out=100)
    print(f"error={error:6.2f}  output={out:8.3f}") 

=======
for error in [10.0, 8.0, 5.0, 2.0, 0.0]:
    out = pid.compute(error, max_out=100)
    print(f"error={error:6.2f}  output={out:8.3f}") 

>>>>>>> 1c9a5fa13f067e6d2ba5ae320e42175473786f29
"""
