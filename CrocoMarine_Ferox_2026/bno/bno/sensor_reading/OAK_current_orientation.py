"""
Standalone orientation reader for an OAK-D camera with a BNO086 IMU,
using the triple-sensor fusion (accelerometer + gyroscope + magnetometer)
that the BNO086 runs on-chip as its ROTATION_VECTOR report.

The BNO086 calibrates itself continuously while it runs. Its accuracy
estimate (0 = unreliable, 3 = high) is stored and shown in the demo so you
can see when the heading is trustworthy. Yaw is referenced to magnetic north
when the magnetometer is calibrated, so it does not drift like a
gyro-only yaw. Magnetic disturbances near metal or motors can still bend it.

Euler angles use a body-frame order that moves with the sensor:
    R = Rz(yaw) * Ry(roll) * Rx(pitch)
Yaw is applied first, about the sensor's Z axis. Roll is applied second, about
the sensor's new Y axis. Pitch is applied last, about the sensor's new X axis.
Roll is the middle angle, so it squeezes toward +/-90 deg at gimbal lock.

Use from another file:
    from get_quat import get_quat_readings, get_euler_readings, get_accuracy, close_imu
    q = get_quat_readings()      # [w, x, y, z] as a numpy array, or None
    e = get_euler_readings()     # [pitch, yaw, roll] in degrees, or None
    acc = get_accuracy()         # 0 to 3, or None before the first sample
    close_imu()                  # when you are finished

Requires the depthai package (v2 API). Close any other program that is using
the OAK-D before running this.
"""
import math
import numpy as np
import depthai as dai


IMU_RATE_HZ = 100          # report rate for the rotation vector
QUEUE_SIZE = 50            # host-side queue depth (we only keep the newest)


class _ImuReader:
    def __init__(self):
        pipeline = dai.Pipeline()

        imu = pipeline.create(dai.node.IMU)
        imu.enableIMUSensor(dai.IMUSensor.ROTATION_VECTOR, IMU_RATE_HZ)
        imu.setBatchReportThreshold(1)
        imu.setMaxBatchReports(10)

        xout = pipeline.create(dai.node.XLinkOut)
        xout.setStreamName("imu")
        imu.out.link(xout.input)

        self.device = dai.Device(pipeline)
        self.queue = self.device.getOutputQueue(
            name="imu", maxSize=QUEUE_SIZE, blocking=False)

        self.q = None          # latest unit quaternion [w, x, y, z]
        self.accuracy = None   # latest accuracy estimate, 0 to 3

    def update(self):
        """Read all waiting packets and keep only the newest valid sample."""
        imu_data = self.queue.tryGet()
        if imu_data is None:
            return
        for packet in imu_data.packets:
            rv = packet.rotationVector
            # depthai gives (real, i, j, k) = (w, x, y, z)
            q = np.array([rv.real, rv.i, rv.j, rv.k], dtype=float)
            norm = np.linalg.norm(q)
            if norm < 1e-9:
                continue
            self.q = q / norm
            self.accuracy = getattr(rv, "accuracy", None)

    def close(self):
        self.device.close()


_reader = None


def _get_reader():
    """Open the OAK-D on first call and reuse it after that."""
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


def get_accuracy():
    """Latest BNO086 accuracy estimate: 0 unreliable, 1 low, 2 medium, 3 high.
    Returns None before the first sample. Never blocks."""
    reader = _get_reader()
    reader.update()
    return reader.accuracy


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
    Yaw is referenced to magnetic north once the magnetometer is calibrated."""
    q = get_quat_readings()
    if q is None:
        return None
    pitch, roll, yaw = _matrix_to_euler_zyx(_quat_to_matrix(q))
    return [pitch, yaw, roll]


def close_imu():
    """Close the OAK-D. Call once when you are finished."""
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
                acc = get_accuracy()
                print(f"q_curr [{q[0]:+.4f}, {q[1]:+.4f}, {q[2]:+.4f}, {q[3]:+.4f}]   "
                      f"euler pitch {e[0]:+8.2f}  yaw {e[1]:+8.2f}  roll {e[2]:+8.2f}   "
                      f"acc {acc}")
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        close_imu()