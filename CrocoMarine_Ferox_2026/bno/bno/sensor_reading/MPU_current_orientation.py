"""
Standalone orientation reader for an MPU9250 with Madgwick fusion on an Arduino.

The Arduino sends one line per sample over serial:
    w,x,y,z,ax,ay,az,gx,gy,gz,temp
where [w, x, y, z] is the Madgwick quaternion. It uses accel + gyro only
(no magnetometer), so yaw drifts over time and is not an absolute heading.

Euler angles use a body-frame order that moves with the sensor:
    R = Rz(yaw) * Ry(roll) * Rx(pitch)
Yaw is applied first, about the sensor's Z axis. Roll is applied second, about
the sensor's new Y axis. Pitch is applied last, about the sensor's new X axis.
Roll is the middle angle, so it squeezes toward +/-90 deg at gimbal lock.

Use from another file:
    from get_quat import get_quat_readings, get_euler_readings, close_imu
    q = get_quat_readings()      # [w, x, y, z] as a numpy array, or None
    e = get_euler_readings()     # [pitch, yaw, roll] in degrees, or None
    close_imu()                  # when you are finished

Close the Arduino Serial Monitor before running this, since only one program
can hold the serial port at a time.
"""
import math
import numpy as np
import serial


PORT = "/dev/ttyACM0"      # Windows example: "COM6"
BAUD = 115200
SERIAL_TIMEOUT_S = 0.0     # non-blocking reads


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


# ---------- quaternion -> rotation matrix -> Euler ----------
def _quat_to_matrix(q):
    """3x3 rotation matrix (list of rows) for a unit quaternion (w, x, y, z)."""
    w, x, y, z = q
    return [
        [1 - 2 * (y * y + z * z), 2 * (x * y - w * z),     2 * (x * z + w * y)],
        [2 * (x * y + w * z),     1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
        [2 * (x * z - w * y),     2 * (y * z + w * x),     1 - 2 * (x * x + y * y)],
    ]


def _matrix_to_euler_zyx(R):
    """Angles in degrees for R = Rz(c) * Ry(b) * Rx(a).
    Returns (a, b, c) = (pitch, roll, yaw)."""
    b = math.asin(max(-1.0, min(1.0, -R[2][0])))   # middle: roll (Y)
    a = math.atan2(R[2][1], R[2][2])               # last: pitch (X)
    c = math.atan2(R[1][0], R[0][0])               # first: yaw (Z)
    return tuple(math.degrees(v) for v in (a, b, c))


def get_euler_readings():
    """Current orientation as [pitch, yaw, roll] Euler angles in degrees,
    or None if no sample has arrived yet. Never blocks.

    Roll is the middle angle and squeezes toward +/-90 deg at gimbal lock.
    Yaw is not absolute and will drift over time."""
    q = get_quat_readings()
    if q is None:
        return None
    pitch, roll, yaw = _matrix_to_euler_zyx(_quat_to_matrix(q))
    return [pitch, yaw, roll]


def close_imu():
    """Close the serial port. Call once when you are finished."""
    global _reader
    if _reader is not None:
        _reader.close()
        _reader = None


if __name__ == "__main__":
    import time
    try:
        while True:
            q = get_quat_readings()
            if q is None:
                print("Waiting for data...")
            else:
                e = get_euler_readings()
                print(f"q_curr [{q[0]:+.4f}, {q[1]:+.4f}, {q[2]:+.4f}, {q[3]:+.4f}]   "
                      f"euler pitch {e[0]:+8.2f}  yaw {e[1]:+8.2f}  roll {e[2]:+8.2f}")
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        close_imu()