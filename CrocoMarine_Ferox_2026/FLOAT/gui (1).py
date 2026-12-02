import sys
import os
import serial
import serial.tools.list_ports
import time
import matplotlib
import pandas as pd
matplotlib.use('Qt5Agg')
matplotlib.rcParams.update({
    'font.family': 'serif',
    'font.size': 11,
    'axes.labelsize': 12,
    'axes.titlesize': 13,
    'xtick.labelsize': 10,
    'ytick.labelsize': 10,
    'legend.fontsize': 10,
    'figure.dpi': 100,
    'axes.grid': True,
    'grid.alpha': 0.4,
    'grid.linestyle': '--',
    'axes.spines.top': False,
    'axes.spines.right': False,
    'lines.linewidth': 1.8,
    'lines.markersize': 5,
})
from PyQt5 import QtCore, QtWidgets
from PyQt5.QtWidgets import QMainWindow, QFileDialog
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt5.QtCore import pyqtSignal, QThread


def find_esp_port():
    ports = serial.tools.list_ports.comports()

    for port in ports:
        description = port.description.lower()
        manufacturer = (port.manufacturer or "").lower()
        if ('cp210' in description or
            'ch340' in description or
            'ch341' in description or
            'silicon labs' in manufacturer or
            'esp' in description or
            'uart bridge' in description):
            return port.device

    for port in ports:
        if port.vid and port.pid:
            if ((port.vid == 0x10C4 and port.pid == 0xEA60) or
                (port.vid == 0x1A86 and port.pid == 0x7523) or
                (port.vid == 0x1A86 and port.pid == 0x55D4)):
                return port.device

    return None


class SerialWorker(QThread):
    new_data = pyqtSignal(float, float, float)
    msg_received = pyqtSignal(str)
    download_done = pyqtSignal()

    def __init__(self, port=None):
        super().__init__()
        self.port = port
        self.running = True
        self.ser = None

    def run(self):
        if self.port is None:
            self.msg_received.emit("No ESP32 (Station) found! Please check connection.")
            return

        try:
            self.ser = serial.Serial(self.port, 115200, timeout=0.1)
            self.msg_received.emit(f"Connected to Station on {self.port}")
            time.sleep(2)

            while self.running:
                if self.ser.in_waiting > 0:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if not line:
                        continue

                    if line.startswith("DATA,"):
                        try:
                            parts = line.split(',')
                            t = float(parts[1])
                            p = float(parts[2])
                            d = float(parts[3])
                            self.new_data.emit(t, p, d)
                        except Exception:
                            pass

                    elif line == "DONE":
                        self.download_done.emit()

                    elif line.startswith("MSG:"):
                        msg = line[4:].strip()
                        self.msg_received.emit(msg)

            self.ser.close()

        except Exception as e:
            self.msg_received.emit(f"Serial Error: {e}")

    def send_cmd(self, char):
        if self.ser and self.ser.is_open:
            self.ser.write(char.encode())
            self.ser.flush()


class MplCanvas(FigureCanvasQTAgg):
    def __init__(self, parent=None):
        fig = Figure(figsize=(6, 4), dpi=100)
        self.axes = fig.add_subplot(111)
        self.axes.set_xlabel("Time (s)")
        self.axes.set_ylabel("Depth (m)")
        self.axes.set_title("Live Dive Profile")
        super(MplCanvas, self).__init__(fig)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.time_data = []
        self.depth_data = []

        self.setWindowTitle("Crocomarine ROV Float GUI")
        self.resize(900, 700)

        main_widget = QtWidgets.QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QtWidgets.QVBoxLayout(main_widget)

        self.canvas = MplCanvas()
        main_layout.addWidget(self.canvas)

        self.status = QtWidgets.QLabel("Status: Searching for Station ESP32...")
        self.status.setAlignment(QtCore.Qt.AlignCenter)
        self.status.setStyleSheet(
            "font-size: 14px; font-weight: bold; color: #2c3e50; padding: 10px;"
        )
        main_layout.addWidget(self.status)

        button_layout = QtWidgets.QHBoxLayout()
        self.btn_dive = QtWidgets.QPushButton("1. START FLOAT PROCESS")
        self.btn_download = QtWidgets.QPushButton("2. DOWNLOAD FLOAT DATA")
        self.btn_plot_csv = QtWidgets.QPushButton("3. PLOT USING CSV")
        self.btn_refresh = QtWidgets.QPushButton("Refresh COM Port")

        self.btn_dive.setMinimumHeight(50)
        self.btn_download.setMinimumHeight(50)
        self.btn_plot_csv.setMinimumHeight(50)
        self.btn_refresh.setMinimumHeight(50)

        button_layout.addWidget(self.btn_dive)
        button_layout.addWidget(self.btn_download)
        button_layout.addWidget(self.btn_plot_csv)
        button_layout.addWidget(self.btn_refresh)
        main_layout.addLayout(button_layout)

        self.btn_dive.setEnabled(False)
        self.btn_download.setEnabled(False)

        self.worker = None
        self.connect_to_esp()

        self.btn_dive.clicked.connect(self.send_dive_cmd)
        self.btn_download.clicked.connect(self.start_download)
        self.btn_plot_csv.clicked.connect(self.plot_using_csv)
        self.btn_refresh.clicked.connect(self.refresh_connection)

    def connect_to_esp(self):
        esp_port = find_esp_port()

        if esp_port:
            self.update_status_label(f"Found Station ESP32 on {esp_port}. Connecting...")

            if self.worker:
                self.worker.running = False
                self.worker.quit()
                self.worker.wait()

            self.worker = SerialWorker(port=esp_port)
            self.worker.msg_received.connect(self.update_status_label)
            self.worker.new_data.connect(self.collect_data)
            self.worker.download_done.connect(self.plot_data)
            self.worker.start()

            self.btn_dive.setEnabled(True)
            self.btn_download.setEnabled(True)
        else:
            self.update_status_label("No Station ESP32 found! Please connect and click Refresh.")
            self.btn_dive.setEnabled(False)
            self.btn_download.setEnabled(False)

    def refresh_connection(self):
        self.update_status_label("Searching for Station ESP32...")
        self.connect_to_esp()

    def update_status_label(self, text):
        self.status.setText(f"Status: {text}")

    def send_dive_cmd(self):
        if self.worker:
            self.worker.send_cmd('1')
            self.update_status_label("SENT COMMAND '1' -> Float starting mission...")

    def start_download(self):
        if self.worker:
            self.time_data.clear()
            self.depth_data.clear()
            self.worker.send_cmd('2')
            self.update_status_label("SENT COMMAND '2' -> Downloading data...")

    def collect_data(self, t, p, d):
        self.time_data.append(t)
        self.depth_data.append(d)
        if len(self.time_data) % 5 == 0:
            self.update_status_label(f"Received {len(self.time_data)} data points...")

    def plot_data(self):
        self.canvas.axes.clear()
        if self.time_data:
            self.canvas.axes.plot(
                self.time_data, self.depth_data,
                'b-o', markersize=4, label='Dive Profile'
            )
            self.canvas.axes.invert_yaxis()
            self.canvas.axes.set_xlabel("Time (s)")
            self.canvas.axes.set_ylabel("Depth (m)")
            self.canvas.axes.set_title("Vertical Dive Profile")
            self.canvas.axes.legend()
            self.canvas.axes.grid(True, alpha=0.3)
        else:
            self.canvas.axes.text(
                0.5, 0.5, "No data received",
                ha='center', va='center', transform=self.canvas.axes.transAxes
            )

        self.canvas.draw()
        self.update_status_label(
            f"DOWNLOAD COMPLETE - {len(self.time_data)} points plotted."
        )

    def plot_using_csv(self):
        options = QFileDialog.Options()
        file_dialog = QFileDialog()
        file_path, _ = file_dialog.getOpenFileName(
            self,
            "Select a file",
            "",
            "CSV Files (*.csv);;All Files (*);;Text Files (*.txt)",
            options=options,
        )

        if not file_path:
            return

        if not os.path.exists(file_path):
            with open(file_path, "w", encoding="utf-8", newline="") as csv_file:
                csv_file.write("time,pressure\n")
            self.update_status_label(
                f"CSV file created: {os.path.basename(file_path)}"
            )
            return

        df = pd.read_csv(file_path)

        if df.shape[1] < 2:
            self.update_status_label(
                "CSV must contain at least 2 columns to plot."
            )
            return

        self.canvas.axes.clear()
        self.canvas.axes.plot(df.iloc[:, 0], df.iloc[:, 1], label="pressure")
        self.canvas.axes.legend(loc="best")
        self.canvas.axes.set_xlabel("Time")
        self.canvas.axes.set_ylabel("Pressure")
        self.canvas.axes.set_title("CSV Plot")
        self.canvas.draw()
        self.update_status_label(
            f"CSV plotted successfully: {os.path.basename(file_path)}"
        )


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())
