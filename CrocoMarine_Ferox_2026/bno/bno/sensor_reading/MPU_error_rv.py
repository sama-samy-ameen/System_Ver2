"""
Orientation reader and rotation-vector error for an MPU9250 with Madgwick
fusion on an Arduino.

The Arduino sends one line per sample over serial:
    w,x,y,z,ax,ay,az,gx,gy,gz,temp
where [w, x, y, z] is the Madgwick quaternion. It uses accel + gyro only
(no magnetometer), so yaw drifts over time and is not an absolute heading.

Error definition (same as the reference viewer, body frame of the setpoint):
    qe = conj(q_set) * q_cur
The rotation vector is the axis-angle form of qe, in degrees. Its length is
the total error angle, from 0 to 180 deg.

Use from another file:
    from get_quat import get_quat_readings, get_rv, close_imu
    q_cur = get_quat_readings()          # [w, x, y, z] numpy array, or None
    rv = get_rv(q_cur, q_set)            # [x, y, z] degrees, or None
    close_imu()                          # when you are finished

Close the Arduino Serial Monitor before running this, since only one program
can hold the serial port at a time.
"""
import math
import numpy as np
import serial


PORT = "/dev/ttyACM0"      # Windows example: "COM6"
BAUD = 115200
SERIAL_TIMEOUT_S = 0.0     # non-blocking reads


# ---------- quaternion helpers, format [w, x, y, z] ----------
def _qmul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return np.array([
        w1*w2 - x1*x2 - y1*y2 - z1*z2,
        w1*x2 + x1*w2 + y1*z2 - z1*y2,
        w1*y2 - x1*z2 + y1*w2 + z1*x2,
        w1*z2 + x1*y2 - y1*x2 + z1*w2,
    ])


def _qconj(q):
    return np.array([q[0], -q[1], -q[2], -q[3]])


# ---------- serial reader ----------
class _ImuReader:
    def __init__(self, port=PORT, baud=BAUD):
        self.ser = serial.Serial(port, baud, timeout=SERIAL_TIMEOUT_S)
        self.buf = b""
        self.q = None          # latest unit quaternion [w, x, y, z]

    def update(self):
        """Read waiting bytes and keep only the newest valid sample."""
        n = self.ser.in_waiting
        if n:
            self.buf += self.ser.read(n)
        while b"\n" in self.buf:
            line, self.buf = self.buf.split(b"\n", 1)
            self._parse(line.decode("utf-8", errors="ignore").strip())

    def _parse(self, line):
        if not line or line.startswith("#"):
            return
        parts = line.split(",")
        if len(parts) != 11:
            return
        try:
            v = [float(p) for p in parts[0:4]]
        except ValueError:
            return
        q = np.array(v)
        norm = np.linalg.norm(q)
        if norm < 1e-9:
            return
        self.q = q / norm

    def close(self):
        self.ser.close()


_reader = None


def _get_reader():
    """Open the serial port on first call and reuse it after that."""
    global _reader
    if _reader is None:
        _reader = _ImuReader()
    return _reader


def get_quat_readings():
    """Current orientation as a unit quaternion [w, x, y, z] (numpy array),
    or None if no sample has arrived yet. Never blocks."""
    reader = _get_reader()
    reader.update()
    if reader.q is None:
        return None
    return reader.q.copy()


# ---------- error as a rotation vector ----------
def get_rv(q_cur, q_set):
    """Rotation vector [x, y, z] in degrees for the error from q_set to q_cur.

    qe = conj(q_set) * q_cur is expressed in the setpoint's body frame.
    The vector's direction is the axis of the error turn, and its length is
    the total error angle (0 to 180 deg). Returns None if either input is None.
    """
    if q_cur is None or q_set is None:
        return None
    q_cur = np.asarray(q_cur, dtype=float)
    q_set = np.asarray(q_set, dtype=float)

    qe = _qmul(_qconj(q_set), q_cur)
    qe = qe / np.linalg.norm(qe)
    w, v = qe[0], qe[1:]
    if w < 0:                              # shorter rotation
        w, v = -w, -v

    s = np.linalg.norm(v)
    angle = 2 * math.atan2(s, w)           # 0 to pi
    axis = v / s if s > 1e-9 else np.zeros(3)
    return np.degrees(angle * axis).tolist()


def close_imu():
    """Close the serial port. Call once when you are finished."""
    global _reader
    if _reader is not None:
        _reader.close()
        _reader = None


if __name__ == "__main__":
    import time
    q_set = None
    try:
        while True:
            q_cur = get_quat_readings()
            if q_cur is None:
                print("Waiting for data...")
            else:
                if q_set is None:
                    q_set = q_cur.copy()   # first valid sample becomes the setpoint
                    print(f"Setpoint set to [{q_set[0]:+.4f}, {q_set[1]:+.4f}, "
                          f"{q_set[2]:+.4f}, {q_set[3]:+.4f}]")
                rv = get_rv(q_cur, q_set)
                print(f"rv [deg]  pitch: {rv[0]:+8.2f}   roll: {rv[1]:+8.2f}   yaw: {rv[2]:+8.2f}   total: {np.linalg.norm(rv):7.2f}")
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        close_imu()