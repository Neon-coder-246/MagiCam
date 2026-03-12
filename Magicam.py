import sys
import cv2
import os
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import QImage, QPixmap, QPainter, QPen
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QComboBox, QCheckBox, QFileDialog, QMainWindow, QAction, QMenu, QFrame
)


# ---------------------------------------------------------
# CAMERA NAME SIMPLIFIER
# ---------------------------------------------------------
def get_camera_name(index):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    try:
        name = cap.get(cv2.CAP_PROP_DEVICE_DESCRIPTION)
    except:
        name = f"Camera {index}"
    cap.release()
    return str(name)


def simplify_name(raw):
    raw_low = raw.lower()

    if "integrated" in raw_low or "internal" in raw_low:
        return "Integrated Camera"
    if "aver" in raw_low or "avermedia" in raw_low or "avervision" in raw_low:
        return "AverVision Device"
    if "usb" in raw_low:
        return "USB Camera"
    if "hd" in raw_low and "webcam" in raw_low:
        return "HD Webcam"

    return raw.title()


# ---------------------------------------------------------
# CONFIG WINDOW
# ---------------------------------------------------------
class ConfigWindow(QWidget):
    def __init__(self, start_callback, default_cam=0, default_res=(640, 480), default_inv=False):
        super().__init__()
        self.start_callback = start_callback
        self.setWindowTitle("MagiCam – Configuration")

        layout = QVBoxLayout()

        # Camera selection
        self.camera_dropdown = QComboBox()
        for i in range(10):
            cap = cv2.VideoCapture(i)
            if cap.read()[0]:
                raw_name = get_camera_name(i)
                simple = simplify_name(raw_name)
                self.camera_dropdown.addItem(simple, i)
            cap.release()

        # Set default camera
        idx = self.camera_dropdown.findData(default_cam)
        if idx >= 0:
            self.camera_dropdown.setCurrentIndex(idx)

        # Resolution selection
        self.res_dropdown = QComboBox()
        self.resolutions = [
            (640, 480),
            (1280, 720),
            (1920, 1080)
        ]
        for w, h in self.resolutions:
            self.res_dropdown.addItem(f"{w} x {h}", (w, h))

        # Set default resolution
        for i, res in enumerate(self.resolutions):
            if res == default_res:
                self.res_dropdown.setCurrentIndex(i)

        # Invert preview
        self.invert_checkbox = QCheckBox("Invert preview")
        self.invert_checkbox.setChecked(default_inv)

        # Start button
        start_btn = QPushButton("Start MagiCam")
        start_btn.clicked.connect(self.start_pressed)

        layout.addWidget(QLabel("Camera:"))
        layout.addWidget(self.camera_dropdown)
        layout.addWidget(QLabel("Resolution:"))
        layout.addWidget(self.res_dropdown)
        layout.addWidget(self.invert_checkbox)
        layout.addWidget(start_btn)

        self.setLayout(layout)

    def start_pressed(self):
        cam_id = self.camera_dropdown.currentData()
        resolution = self.res_dropdown.currentData()
        invert = self.invert_checkbox.isChecked()

        # SAVE CONFIG
        with open("config.txt", "w") as f:
            f.write(f"camera={cam_id}\n")
            f.write(f"resolution={resolution[0]}x{resolution[1]}\n")
            f.write(f"invert={1 if invert else 0}\n")

        self.start_callback(cam_id, resolution, invert)
        self.close()


# ---------------------------------------------------------
# PREVIEW WINDOW
# ---------------------------------------------------------
class PreviewWindow(QMainWindow):
    def __init__(self, cam_id, resolution, invert):
        super().__init__()
        self.setWindowTitle("MagiCam – Preview")
        self.cam_id = cam_id
        self.resolution = resolution
        self.invert = invert
        self.paused = False
        self.drawing_mode = False
        self.last_point = QPoint()

        # Camera
        self.cap = cv2.VideoCapture(cam_id)
        w, h = resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)

        # Main preview label
        self.label = QLabel()
        self.label.setAlignment(Qt.AlignCenter)
        self.setCentralWidget(self.label)

        # Drawing canvas
        self.canvas = QPixmap(w, h)
        self.canvas.fill(Qt.transparent)

        # Timer for preview
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(30)

        # Menu bar
        self.build_menu()

        # Drawing sidebar
        self.build_drawing_sidebar()

    # ---------------------------------------------------------
    # MENU BAR
    # ---------------------------------------------------------
    def build_menu(self):
        menubar = self.menuBar()

        # FILE
        file_menu = menubar.addMenu("File")

        update_action = QAction("App update manager", self)
        update_action.triggered.connect(lambda: print("Update manager placeholder"))
        file_menu.addAction(update_action)

        pause_action = QAction("Pause preview", self)
        pause_action.triggered.connect(self.toggle_pause)
        file_menu.addAction(pause_action)

        save_action = QAction("Download picture from preview", self)
        save_action.triggered.connect(self.save_frame)
        file_menu.addAction(save_action)

        # PREVIEW
        preview_menu = menubar.addMenu("Preview")

        # Camera submenu
        cam_menu = QMenu("Camera", self)
        for i in range(10):
            cap = cv2.VideoCapture(i)
            if cap.read()[0]:
                raw_name = get_camera_name(i)
                simple = simplify_name(raw_name)
                act = QAction(simple, self)
                act.triggered.connect(lambda _, x=i: self.switch_camera(x))
                cam_menu.addAction(act)
            cap.release()
        preview_menu.addMenu(cam_menu)

        # Drawing mode
        draw_action = QAction("Drawing mode", self)
        draw_action.triggered.connect(self.toggle_drawing_mode)
        preview_menu.addAction(draw_action)

        # End
        end_action = QAction("End", self)
        end_action.triggered.connect(self.close)
        preview_menu.addAction(end_action)

        # CONFIG
        config_menu = menubar.addMenu("Config")
        open_config = QAction("Open config window", self)
        open_config.triggered.connect(self.open_config_window)
        config_menu.addAction(open_config)

    # ---------------------------------------------------------
    # DRAWING SIDEBAR
    # ---------------------------------------------------------
    def build_drawing_sidebar(self):
        self.sidebar = QFrame(self)
        self.sidebar.setFrameShape(QFrame.StyledPanel)
        self.sidebar.setGeometry(0, 20, 150, 300)
        self.sidebar.hide()

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Drawing Tools"))
        layout.addWidget(QLabel("Pen, Eraser, etc. (placeholder)"))
        self.sidebar.setLayout(layout)

    # ---------------------------------------------------------
    # CAMERA + PREVIEW
    # ---------------------------------------------------------
    def update_frame(self):
        if self.paused:
            return

        ret, frame = self.cap.read()
        if not ret:
            return

        if self.invert:
            frame = cv2.flip(frame, 1)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        bytes_per_line = ch * w
        qt_img = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)

        # Merge drawing canvas
        painter = QPainter()
        pix = QPixmap.fromImage(qt_img)
        painter.begin(pix)
        painter.drawPixmap(0, 0, self.canvas)
        painter.end()

        self.label.setPixmap(pix)

    # ---------------------------------------------------------
    # MENU ACTIONS
    # ---------------------------------------------------------
    def toggle_pause(self):
        self.paused = not self.paused

    def save_frame(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Image", "", "PNG Files (*.png)")
        if path:
            pix = self.label.pixmap()
            pix.save(path, "PNG")

    def switch_camera(self, cam_id):
        self.cap.release()
        self.cap = cv2.VideoCapture(cam_id)
        self.cam_id = cam_id

    def toggle_drawing_mode(self):
        self.drawing_mode = not self.drawing_mode
        self.sidebar.setVisible(self.drawing_mode)

    def open_config_window(self):
        saved = MagiCamApp.load_config_static()
        cam, res, inv = saved
        self.config = ConfigWindow(self.apply_config, cam, res, inv)
        self.config.show()

    def apply_config(self, cam_id, resolution, invert):
        self.switch_camera(cam_id)
        self.resolution = resolution
        self.invert = invert

    # ---------------------------------------------------------
    # DRAWING EVENTS
    # ---------------------------------------------------------
    def mousePressEvent(self, event):
        if self.drawing_mode:
            self.last_point = event.pos()

    def mouseMoveEvent(self, event):
        if self.drawing_mode and event.buttons() & Qt.LeftButton:
            painter = QPainter(self.canvas)
            pen = QPen(Qt.red, 3, Qt.SolidLine)
            painter.setPen(pen)
            painter.drawLine(self.last_point, event.pos())
            painter.end()
            self.last_point = event.pos()

    def closeEvent(self, event):
        self.cap.release()
        event.accept()


# ---------------------------------------------------------
# MAIN APP
# ---------------------------------------------------------
class MagiCamApp:
    def __init__(self):
        self.app = QApplication(sys.argv)

        saved = self.load_config()
        if saved:
            cam, res, inv = saved
            self.config = ConfigWindow(self.start_preview, cam, res, inv)
        else:
            self.config = ConfigWindow(self.start_preview)

        self.config.show()

    @staticmethod
    def load_config_static():
        if not os.path.exists("config.txt"):
            return (0, (640, 480), False)

        config = {}
        with open("config.txt", "r") as f:
            for line in f:
                if "=" in line:
                    key, value = line.strip().split("=")
                    config[key] = value

        cam = int(config.get("camera", 0))
        res = config.get("resolution", "640x480")
        w, h = map(int, res.split("x"))
        invert = bool(int(config.get("invert", 0)))

        return cam, (w, h), invert

    def load_config(self):
        return self.load_config_static()

    def start_preview(self, cam_id, resolution, invert):
        self.preview = PreviewWindow(cam_id, resolution, invert)
        self.preview.show()

    def run(self):
        sys.exit(self.app.exec_())


if __name__ == "__main__":
    MagiCamApp().run()
