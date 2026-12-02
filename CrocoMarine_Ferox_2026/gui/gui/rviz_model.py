#!/usr/bin/env python3

import os
import shutil
import importlib
import re
from PyQt5.QtCore import QProcess, QProcessEnvironment, QTimer, Qt
from PyQt5.QtGui import QWindow
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton

try:
    # ROS1 style Python bindings. These are usually unavailable in ROS2 setups.
    rviz = importlib.import_module("rviz.bindings")
    RVIZ_BINDINGS_AVAILABLE = True
except Exception:
    rviz = None
    RVIZ_BINDINGS_AVAILABLE = False


class RVizWidget(QWidget):
    def __init__(self, config_file):
        super(RVizWidget, self).__init__()
        self.config_file = config_file
        # Use external RViz2 window by default for stability.
        self.embed_disabled = os.environ.get("ROV_DISABLE_RVIZ_EMBED", "1") == "1"
        self.embed_process = None
        self.rviz_process = None
        self.foreign_window = None
        self.window_container = None
        self.grid_display = None
        self.info_label = None
        self._embed_stdout_buffer = ""
        self.embed_watchdog = None
        self._rviz_stderr_buffer = ""
        self._rviz_retry_count = 0
        self._rviz_backend = None
        self._rviz_use_config = True
        self._rviz_watchdog = None
        self._rviz_path = None
        self._closing = False
        self._rviz_auto_relaunches = 0
        self.external_viewer_process = None
        self._external_stderr_buffer = ""

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        if self.embed_disabled:
            self._init_external_only_mode()
        elif RVIZ_BINDINGS_AVAILABLE:
            self._init_embedded_rviz()
        else:
            self._init_cpp_embed_fallback()

    def _init_external_only_mode(self):
        self.info_label = QLabel(
            "Opening live RViz2 model viewer in a separate window."
        )
        self.info_label.setWordWrap(True)
        self.layout.addWidget(self.info_label)

        launch_button = QPushButton("Relaunch Live 3D Model")
        launch_button.clicked.connect(self.launch_rviz2)
        self.layout.addWidget(launch_button)

        QTimer.singleShot(0, self.launch_rviz2)

    def _launch_rviz2_detached(self):
        rviz2_path = shutil.which("rviz2")
        if rviz2_path is None and os.path.exists("/opt/ros/humble/bin/rviz2"):
            rviz2_path = "/opt/ros/humble/bin/rviz2"
        if rviz2_path is None:
            if self.info_label is not None:
                self.info_label.setText("rviz2 executable not found.")
            return

        workspace_root = self._workspace_root()
        rviz_cmd = f'"{rviz2_path}"'
        if self.config_file and os.path.exists(self.config_file):
            rviz_cmd += f' -d "{self.config_file}"'
        rviz_cmd += " --ros-args --log-level warn"
        command = (
            f'source /opt/ros/humble/setup.bash && '
            f'if [ -f "{workspace_root}/install/setup.bash" ]; then source "{workspace_root}/install/setup.bash"; fi && '
            f'env QT_QPA_PLATFORM=xcb XDG_SESSION_TYPE=x11 '
            f'FASTDDS_BUILTIN_TRANSPORTS=UDPv4 QT_OPENGL=software LIBGL_ALWAYS_SOFTWARE=1 LIBGL_DRI3_DISABLE=1 '
            f'{rviz_cmd}'
        )

        if self.external_viewer_process is not None and self.external_viewer_process.state() != QProcess.NotRunning:
            if self.info_label is not None:
                self.info_label.setText("Live model viewer is already running.")
            return

        self._external_stderr_buffer = ""
        self.external_viewer_process = QProcess(self)
        self.external_viewer_process.readyReadStandardError.connect(self._on_external_viewer_stderr)
        self.external_viewer_process.started.connect(self._on_external_viewer_started)
        self.external_viewer_process.errorOccurred.connect(self._on_external_viewer_error)
        self.external_viewer_process.finished.connect(self._on_external_viewer_finished)
        self.external_viewer_process.start("bash", ["-lc", command])

        if self.info_label is not None:
            self.info_label.setText("Starting live model viewer window...")

    def _on_external_viewer_started(self):
        if self.info_label is not None:
            self.info_label.setText("Black live model window launched.")
        # Bring RViz window to front after a brief delay (time for window to render)
        QTimer.singleShot(500, self._bring_rviz_to_front)

    def _bring_rviz_to_front(self):
        """Use xdotool to bring RViz window to front and focus it."""
        try:
            import subprocess
            # Search for rviz2 window and bring it to front
            subprocess.run(
                ["bash", "-c", "wmctrl -a rviz2 2>/dev/null || xdotool search --name rviz2 windowactivate 2>/dev/null || true"],
                timeout=2
            )
        except Exception:
            # Silently fail if xdotool/wmctrl not available
            pass

    def _on_external_viewer_error(self, error):
        error_names = {
            int(QProcess.FailedToStart): "FailedToStart",
            int(QProcess.Crashed): "Crashed",
            int(QProcess.Timedout): "Timedout",
            int(QProcess.ReadError): "ReadError",
            int(QProcess.WriteError): "WriteError",
            int(QProcess.UnknownError): "UnknownError",
        }
        if self.info_label is not None:
            self.info_label.setText(
                f"Live model viewer failed: {error_names.get(int(error), str(int(error)))}"
            )

    def _on_external_viewer_finished(self, exit_code, exit_status):
        if self._closing:
            return
        last = ""
        lines = [ln.strip() for ln in self._external_stderr_buffer.splitlines() if ln.strip()]
        if lines:
            last = f" Last error: {lines[-1]}"
        if exit_code == 11:
            if self.info_label is not None:
                self.info_label.setText(
                    f"Live model viewer crashed (code 11). Black viewer failed to stay alive.{last}"
                )
            return
        if self.info_label is not None:
            self.info_label.setText(f"Live model viewer exited (code {exit_code}).{last}")

    def _on_external_viewer_stderr(self):
        if self.external_viewer_process is None:
            return
        text = bytes(self.external_viewer_process.readAllStandardError()).decode(errors="ignore")
        self._external_stderr_buffer += text

    def _init_embedded_rviz(self):
        self.frame = rviz.VisualizationFrame()
        self.frame.setSplashPath("")
        self.frame.initialize()

        reader = rviz.YamlConfigReader()
        config = rviz.Config()
        reader.readFile(config, self.config_file)
        self.frame.load(config)

        self.frame.setMenuBar(None)
        self.frame.setStatusBar(None)
        self.frame.setHideButtonVisibility(False)

        manager = self.frame.getManager()
        if manager is not None and manager.getRootDisplayGroup() is not None:
            self.grid_display = manager.getRootDisplayGroup().getDisplayAt(0)

        self.layout.addWidget(self.frame)

    def _workspace_root(self):
        # gui/gui/rviz_model.py -> workspace root is two levels up from gui package root.
        return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

    def _find_cpp_embed_executable(self):
        workspace_root = self._workspace_root()
        candidates = [
            os.path.join(
                workspace_root,
                "install",
                "rviz_embed_cpp",
                "lib",
                "rviz_embed_cpp",
                "embedded_rviz_panel",
            ),
            shutil.which("embedded_rviz_panel"),
        ]

        for candidate in candidates:
            if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
        return None

    def _init_cpp_embed_fallback(self):
        self.info_label = QLabel("Starting embedded RViz2 panel...")
        self.info_label.setWordWrap(True)
        self.layout.addWidget(self.info_label)

        retry_button = QPushButton("Relaunch 3d Model")
        retry_button.clicked.connect(self.start_cpp_embed)
        self.layout.addWidget(retry_button)

        # Auto-start C++ panel process and embed its native window when ready.
        QTimer.singleShot(0, self.start_cpp_embed)

    def _configure_rviz_process_env(self, process):
        env = QProcessEnvironment.systemEnvironment()

        # Foreign window embedding + OpenGL is more stable with xcb than Wayland.
        session_type = os.environ.get("XDG_SESSION_TYPE", "").strip().lower()
        if session_type == "wayland":
            env.insert("QT_QPA_PLATFORM", "xcb")
            env.insert("XDG_SESSION_TYPE", "x11")

        # Software GL avoids many driver-specific drawable creation failures.
        env.insert("LIBGL_ALWAYS_SOFTWARE", os.environ.get("LIBGL_ALWAYS_SOFTWARE", "1"))
        env.insert("QT_X11_NO_MITSHM", os.environ.get("QT_X11_NO_MITSHM", "1"))

        process.setProcessEnvironment(env)

    def start_cpp_embed(self):
        exe = self._find_cpp_embed_executable()
        if exe is None:
            if self.info_label is not None:
                self.info_label.setText(
                    "C++ embed executable not found. Build workspace first: "
                    "colcon build --packages-select rviz_embed_cpp"
                )
            self.launch_rviz2()
            return

        if self.embed_process is not None and self.embed_process.state() != QProcess.NotRunning:
            return

        if self.info_label is not None:
            self.info_label.setText("Starting embedded RViz2 panel...")

        self.embed_process = QProcess(self)
        self.embed_process.readyReadStandardOutput.connect(self._on_embed_stdout)
        self.embed_process.readyReadStandardError.connect(self._on_embed_stderr)
        self.embed_process.finished.connect(self._on_embed_finished)
        self.embed_process.errorOccurred.connect(self._on_embed_error)
        self._configure_rviz_process_env(self.embed_process)

        # Guard against a stalled startup where process runs but never yields WID.
        if self.embed_watchdog is None:
            self.embed_watchdog = QTimer(self)
            self.embed_watchdog.setSingleShot(True)
            self.embed_watchdog.timeout.connect(self._on_embed_timeout)
        self.embed_watchdog.start(6000)

        workspace_root = self._workspace_root()
        config_arg = f'"{self.config_file}"' if self.config_file and os.path.exists(self.config_file) else ""
        command = (
            f'source /opt/ros/humble/setup.bash && '
            f'if [ -f "{workspace_root}/install/setup.bash" ]; then source "{workspace_root}/install/setup.bash"; fi && '
            f'"{exe}" {config_arg}'
        )
        self.embed_process.start("bash", ["-lc", command])

    def _on_embed_stdout(self):
        if self.embed_process is None:
            return

        text = bytes(self.embed_process.readAllStandardOutput()).decode(errors="ignore")
        self._embed_stdout_buffer += text

        # Accept WID even if logs add prefixes/noise around the line.
        wid_match = re.search(r"WID:(\d+)", self._embed_stdout_buffer)
        if wid_match:
            win_id = int(wid_match.group(1))
            if self.window_container is None:
                self.foreign_window = QWindow.fromWinId(win_id)
                self.window_container = QWidget.createWindowContainer(self.foreign_window, self)
                self.window_container.setFocusPolicy(Qt.StrongFocus)
                self.layout.insertWidget(0, self.window_container)
                if self.embed_watchdog is not None and self.embed_watchdog.isActive():
                    self.embed_watchdog.stop()
                if self.info_label is not None:
                    self.info_label.setText("Embedded RViz2 panel connected.")
            return

        while "\n" in self._embed_stdout_buffer:
            line, self._embed_stdout_buffer = self._embed_stdout_buffer.split("\n", 1)
            if not line.startswith("WID:"):
                continue
            win_id_str = line.replace("WID:", "").strip()
            if not win_id_str.isdigit():
                continue

            win_id = int(win_id_str)
            if self.window_container is not None:
                return

            self.foreign_window = QWindow.fromWinId(win_id)
            self.window_container = QWidget.createWindowContainer(self.foreign_window, self)
            self.window_container.setFocusPolicy(Qt.StrongFocus)
            self.layout.insertWidget(0, self.window_container)
            if self.embed_watchdog is not None and self.embed_watchdog.isActive():
                self.embed_watchdog.stop()
            if self.info_label is not None:
                self.info_label.setText("Embedded RViz2 panel connected.")

    def _on_embed_error(self, error):
        error_names = {
            int(QProcess.FailedToStart): "FailedToStart",
            int(QProcess.Crashed): "Crashed",
            int(QProcess.Timedout): "Timedout",
            int(QProcess.ReadError): "ReadError",
            int(QProcess.WriteError): "WriteError",
            int(QProcess.UnknownError): "UnknownError",
        }
        error_code = int(error)
        error_name = error_names.get(error_code, str(error_code))

        if self.info_label is not None:
            self.info_label.setText(
                f"Embedded RViz process error: {error_name}. Launching rviz2 fallback..."
            )

        # Ensure embed process is not left hanging before switching mode.
        if self.embed_process is not None and self.embed_process.state() != QProcess.NotRunning:
            self.embed_process.terminate()
            self.embed_process.waitForFinished(1000)

        self.launch_rviz2()

    def _on_embed_stderr(self):
        if self.embed_process is None or self.info_label is None:
            return
        # Show only actionable errors, ignore normal RViz debug/info spam.
        text = bytes(self.embed_process.readAllStandardError()).decode(errors="ignore").strip()
        if text:
            last_line = text.splitlines()[-1]
            lowered = last_line.lower()
            if "error" in lowered or "failed" in lowered or "segmentation fault" in lowered:
                self.info_label.setText(last_line)

    def _on_embed_finished(self, exit_code, exit_status):
        if self.embed_watchdog is not None and self.embed_watchdog.isActive():
            self.embed_watchdog.stop()
        if self.window_container is not None:
            return

        if self.info_label is not None:
            self.info_label.setText(
                f"Embedded RViz panel exited early (code {exit_code}). Launching rviz2 fallback."
            )
        self.launch_rviz2()

    def _on_embed_timeout(self):
        if self.window_container is not None:
            return

        # Stalled embed process can block/slow fallback, stop it first.
        if self.embed_process is not None and self.embed_process.state() != QProcess.NotRunning:
            self.embed_process.terminate()
            self.embed_process.waitForFinished(1500)

        if self.info_label is not None:
            self.info_label.setText(
                "Embedded RViz2 timed out. Launching rviz2 fallback now..."
            )
        self.launch_rviz2()

    def launch_rviz2(self, force_standard=False):
        if self.embed_disabled and not force_standard:
            self._launch_rviz2_detached()
            return

        rviz2_path = shutil.which("rviz2")
        if rviz2_path is None and os.path.exists("/opt/ros/humble/bin/rviz2"):
            rviz2_path = "/opt/ros/humble/bin/rviz2"
        if rviz2_path is None:
            rviz2_path = shutil.which("rviz")
        if rviz2_path is None:
            if self.info_label is not None:
                self.info_label.setText("rviz2 executable not found.")
            return

        # First try native/default Qt backend, then retry with explicit backend if needed.
        preferred_backend = "auto"
        self._start_rviz2(rviz2_path, preferred_backend, use_config=True, retry=False)

    def _start_rviz2(self, rviz2_path, backend, use_config, retry):
        if not retry:
            self._rviz_retry_count = 0
        self._rviz_backend = backend
        self._rviz_use_config = use_config
        self._rviz_path = rviz2_path
        self._rviz_stderr_buffer = ""
        if not retry:
            self._rviz_auto_relaunches = 0

        if self._rviz_watchdog is None:
            self._rviz_watchdog = QTimer(self)
            self._rviz_watchdog.setSingleShot(True)
            self._rviz_watchdog.timeout.connect(self._on_rviz_stuck)

        if self.info_label is not None:
            mode = "with config" if use_config else "without config"
            self.info_label.setText(f"Launching rviz2 fallback ({backend}, {mode})...")

        if self.rviz_process is not None and self.rviz_process.state() != QProcess.NotRunning:
            if self.info_label is not None:
                self.info_label.setText("rviz2 fallback is already running.")
            return

        if self.rviz_process is not None:
            self.rviz_process.deleteLater()

        self.rviz_process = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        if backend == "wayland":
            env.insert("QT_QPA_PLATFORM", "wayland")
            env.insert("XDG_SESSION_TYPE", "wayland")
        elif backend == "xcb":
            env.insert("QT_QPA_PLATFORM", "xcb")
            env.insert("XDG_SESSION_TYPE", "x11")
        else:
            # Let Qt choose the native platform plugin.
            env.remove("QT_QPA_PLATFORM")
        # Use safer software GL path to avoid GPU driver crashes.
        env.insert("QT_OPENGL", os.environ.get("QT_OPENGL", "software"))
        env.insert("LIBGL_ALWAYS_SOFTWARE", os.environ.get("LIBGL_ALWAYS_SOFTWARE", "1"))
        env.insert("LIBGL_DRI3_DISABLE", os.environ.get("LIBGL_DRI3_DISABLE", "1"))
        env.insert("QT_X11_NO_MITSHM", os.environ.get("QT_X11_NO_MITSHM", "1"))
        # Avoid FastDDS shared-memory lock issues seen in logs.
        env.insert("FASTDDS_BUILTIN_TRANSPORTS", "UDPv4")
        self.rviz_process.setProcessEnvironment(env)
        self.rviz_process.readyReadStandardError.connect(self._on_rviz_stderr)
        self.rviz_process.started.connect(self._on_rviz_started)
        self.rviz_process.errorOccurred.connect(self._on_rviz_error)
        self.rviz_process.finished.connect(self._on_rviz_finished)

        args = []
        if use_config and self.config_file and os.path.exists(self.config_file):
            args.extend(["-d", self.config_file])
        args.extend(["--ros-args", "--log-level", "warn"])
        self.rviz_process.start(rviz2_path, args)

    def _on_rviz_started(self):
        if self.info_label is not None:
            self.info_label.setText("rviz2 fallback launched in a separate window.")

        # If loading heavy/invalid config stalls rviz at "Initializing",
        # switch to no-config launch after timeout.
        if self._rviz_use_config and self._rviz_watchdog is not None:
            self._rviz_watchdog.start(8000)

    def _on_rviz_error(self, error):
        error_names = {
            int(QProcess.FailedToStart): "FailedToStart",
            int(QProcess.Crashed): "Crashed",
            int(QProcess.Timedout): "Timedout",
            int(QProcess.ReadError): "ReadError",
            int(QProcess.WriteError): "WriteError",
            int(QProcess.UnknownError): "UnknownError",
        }
        error_code = int(error)
        error_name = error_names.get(error_code, str(error_code))

        if self._rviz_retry_count < 2 and self._rviz_path is not None:
            alt_backend = "xcb" if self._rviz_backend in ("auto", "wayland") else "wayland"
            self._rviz_retry_count += 1
            if self.info_label is not None:
                self.info_label.setText(
                    f"rviz2 start error ({error_name}). Retrying with {alt_backend}..."
                )
            self._start_rviz2(self._rviz_path, alt_backend, use_config=True, retry=True)
            return

        if self.info_label is not None:
            self.info_label.setText(f"rviz2 fallback failed to start: {error_name}")

    def _on_rviz_finished(self, exit_code, exit_status):
        if self._rviz_watchdog is not None and self._rviz_watchdog.isActive():
            self._rviz_watchdog.stop()
        if self.window_container is not None:
            return

        # If rviz closes unexpectedly while GUI is still running, relaunch once.
        if (not self._closing and exit_code == 0 and self._rviz_path is not None
                and self._rviz_auto_relaunches < 1):
            self._rviz_auto_relaunches += 1
            if self.info_label is not None:
                self.info_label.setText("rviz2 closed unexpectedly. Relaunching...")
            self._start_rviz2(self._rviz_path, self._rviz_backend or "auto", use_config=True, retry=True)
            return

        # Retry strategy:
        # 1) swap Qt backend (wayland <-> xcb)
        if exit_code != 0 and self._rviz_retry_count < 2:
            rviz2_path = shutil.which("rviz2") or ("/opt/ros/humble/bin/rviz2" if os.path.exists("/opt/ros/humble/bin/rviz2") else shutil.which("rviz"))
            if rviz2_path is not None:
                if self._rviz_retry_count == 0:
                    alt_backend = "xcb" if self._rviz_backend == "wayland" else "wayland"
                    self._rviz_retry_count += 1
                    if self.info_label is not None:
                        self.info_label.setText(f"rviz2 exited (code {exit_code}). Retrying with {alt_backend}...")
                    self._start_rviz2(rviz2_path, alt_backend, use_config=True, retry=True)
                    return

        if self.info_label is not None and self.window_container is None:
            last = ""
            lines = [ln.strip() for ln in self._rviz_stderr_buffer.splitlines() if ln.strip()]
            if lines:
                last = f" Last error: {lines[-1]}"
            self.info_label.setText(f"rviz2 fallback exited (code {exit_code}).{last}")

    def _on_rviz_stuck(self):
        # rviz process is alive but likely stuck while loading config/model.
        if self.rviz_process is None or self.rviz_process.state() == QProcess.NotRunning:
            return

        if self._rviz_use_config and self.info_label is not None:
            self.info_label.setText(
                "rviz2 is still initializing model config. It may take longer for complex meshes."
            )

    def _on_rviz_stderr(self):
        if self.rviz_process is None or self.info_label is None:
            return
        text = bytes(self.rviz_process.readAllStandardError()).decode(errors="ignore")
        self._rviz_stderr_buffer += text
        lines = [ln.strip() for ln in self._rviz_stderr_buffer.splitlines() if ln.strip()]
        if lines:
            last = lines[-1]
            lowered = last.lower()
            if "error" in lowered or "failed" in lowered or "abort" in lowered or "cannot" in lowered:
                self.info_label.setText(last)

    def onThicknessSliderChanged(self, new_value):
        if self.grid_display is not None:
            self.grid_display.subProp("Line Style").subProp("Line Width").setValue(new_value / 1000.0)

    def closeEvent(self, event):
        self._closing = True
        if self.external_viewer_process is not None:
            self.external_viewer_process.terminate()
            self.external_viewer_process.waitForFinished(1000)
        if self.embed_process is not None:
            self.embed_process.terminate()
            self.embed_process.waitForFinished(1000)
        if self.rviz_process is not None:
            self.rviz_process.terminate()
            self.rviz_process.waitForFinished(1000)
        super(RVizWidget, self).closeEvent(event)

