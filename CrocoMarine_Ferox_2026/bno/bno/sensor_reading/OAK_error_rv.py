"""
Orientation reader and rotation-vector error for an OAK-D camera with a
BNO086 IMU, using the triple-sensor fusion (accelerometer + gyroscope +
magnetometer) that the BNO086 runs on-chip as its ROTATION_VECTOR report.

The BNO086 calibrates itself continuously while it runs. Its accuracy
estimate (0 = unreliable, 3 = high) is available from get_accuracy() so you
can tell when the heading is trustworthy. Yaw is referenced to magnetic north
once the magnetometer is calibrated, so it does not drift like a gyro-only
yaw. Magnetic disturbances near metal or motors can still bend it.

Error definition (body frame of the setpoint):
    qe = conj(q_set) * q_cur
The rotation vector is the axis-angle form of qe, in degrees. Its length is
the total error angle, from 0 to 180 deg.

Use from another file:
    from get_quat import get_quat_readings, get_rv, get_accuracy, close_imu
    q_cur = get_quat_readings()          # [w, x, y, z] numpy array, or None
    rv = get_rv(q_cur, q_set)            # [x, y, z] degrees, or None
    acc = get_accuracy()                 # 0 to 3, or None before the first sample
    close_imu()                          # when you are finished

Requires the depthai package (v2 API). Close any other program that is using
the OAK-D before running this.
"""
import math
import numpy as np
import depthai as dai


IMU_RATE_HZ = 100          # report rate for the rotation vector
QUEUE_SIZE = 50            # host-side queue depth (we only keep the newest)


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


# ---------- OAK-D / BNO086 reader ----------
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
    """Close the OAK-D. Call once when you are finished."""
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
                acc = get_accuracy()
                print(f"rv [deg]  pitch: {rv[0]:+8.2f}   roll: {rv[1]:+8.2f}   yaw: {rv[2]:+8.2f}   "
                      f"total: {np.linalg.norm(rv):7.2f}   acc: {acc}")
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        close_imu()