import os
import sys
import cv2
import logging
import sqlite3
import qrcode
import time
import socket
from functools import partial
from datetime import datetime
from pathlib import Path
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtWidgets import QApplication, QWidget, QMessageBox, QInputDialog
from ultralytics import YOLO

from ui_layout import setup_ui
from motion_control import MotionControlMixin


def get_local_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        sock.close()
    return ip


class ModelLoaderThread(QThread):
    models_loaded = pyqtSignal(object, object)
    error = pyqtSignal(str)

    def run(self):
        try:
            basedir = os.path.dirname(os.path.abspath(__file__))
            plate_path = os.path.join(basedir, "train", "weights", "best.pt")
            char_path = os.path.join(basedir, "train2", "weights", "letter_detect_best.pt")
            model_plate = YOLO(plate_path)
            model_char = YOLO(char_path)
            self.models_loaded.emit(model_plate, model_char)
        except Exception as e:
            self.error.emit(str(e))


class PlateProcessThread(QThread):
    result_ready = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, model_plate, model_char, frame):
        super().__init__()
        self.model_plate = model_plate
        self.model_char = model_char
        self.frame = frame

    def run(self):
        try:
            results_plate = self.model_plate(self.frame)
            plate_crop_img = None
            original_plate = ""
            if len(results_plate[0].boxes) > 0:
                box = results_plate[0].boxes[0]
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                plate_crop_img = self.frame[y1:y2, x1:x2]
            plate_text = ""
            char_boxes = []
            if plate_crop_img is not None and plate_crop_img.size > 0:
                results_char = self.model_char(plate_crop_img)
                for box_char in results_char[0].boxes:
                    x1_c = int(box_char.xyxy[0][0])
                    y1_c = int(box_char.xyxy[0][1])
                    label_char = self.model_char.names[int(box_char.cls[0])]
                    if label_char not in [".", "-"]:
                        char_boxes.append((x1_c, y1_c, label_char))
                if char_boxes:
                    y_coords = [y for (_, y, _) in char_boxes]
                    y_diff = max(y_coords) - min(y_coords)
                    is_two_lines = y_diff > (plate_crop_img.shape[0] * 0.3)
                    if is_two_lines:
                        y_threshold = sum(y_coords) / len(y_coords)
                        row1 = [(x, y, char) for (x, y, char) in char_boxes if y < y_threshold]
                        row2 = [(x, y, char) for (x, y, char) in char_boxes if y >= y_threshold]
                        row1_sorted = sorted(row1, key=lambda item: item[0])
                        row2_sorted = sorted(row2, key=lambda item: item[0])
                        plate_text = "".join([char for (_, _, char) in row1_sorted + row2_sorted])
                    else:
                        char_boxes_sorted = sorted(char_boxes, key=lambda item: item[0])
                        plate_text = "".join([char for (_, _, char) in char_boxes_sorted])
                    original_plate = plate_text
            self.result_ready.emit(
                {
                    "plate_crop_img": plate_crop_img,
                    "plate_text": plate_text,
                    "original_plate": original_plate,
                }
            )
        except Exception as e:
            self.error.emit(str(e))


class LicensePlateDetector(QWidget, MotionControlMixin):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hệ Thống Nhận Diện & Đọc Ký Tự Biển Số Xe")
        self.setGeometry(100, 100, 1000, 850)

        self.setup_logging()
        self.model_plate = None
        self.model_char = None
        self.models_ready = False

        self.cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.timer_process = QTimer()
        self.timer_process.timeout.connect(self.process_plate)
        self.latest_frame = None
        self.processing_interval = 5000  # ms
        self.plate_thread = None

        self.ser = None
        self.db_path = Path(__file__).parent / "parking.db"
        self.last_prompt_plate = ""
        self.slot_order = [("Tang 2", s) for s in ["A", "B", "C", "D", "E"]] + [
            ("Tang 3", s) for s in ["A", "B", "C", "D", "E"]
        ]
        self.slot_refresh_timer = QTimer()
        self.slot_refresh_timer.setInterval(3000)  # ms
        self.slot_positions = {
            ("Tang 2", "A"): (19000, 0),
            ("Tang 2", "B"): (19000, 1100),
            ("Tang 2", "C"): (19000, 2400),
            ("Tang 2", "D"): (19000, 3800),
            ("Tang 2", "E"): (19000, 5200),
            ("Tang 3", "A"): (17500, 0),
            ("Tang 3", "B"): (17500, 1000),
            ("Tang 3", "C"): (17500, 1500),
            ("Tang 3", "D"): (17500, 2000),
            ("Tang 3", "E"): (17500, 2500),
        }
        self.pickup_timer = QTimer()
        self.pickup_timer.setInterval(3000)
        self.pickup_timer.timeout.connect(self.process_pickup_requests)

        self.init_motion_control()

        setup_ui(self)
        self.setup_connections()
        self.disable_buttons_initial()

        self.status_label.setText("Trạng thái: đang tải model AI...")
        self.model_loader = ModelLoaderThread()
        self.model_loader.models_loaded.connect(self.on_models_loaded)
        self.model_loader.error.connect(self.on_model_load_error)
        self.model_loader.start()

    def setup_logging(self):
        logging.basicConfig(
            filename="plate_detection.log",
            level=logging.INFO,
            format="%(asctime)s - %(message)s",
        )
        logging.info("Ứng dụng khởi động")

    def disable_buttons_initial(self):
        self.btn_start_cam.setEnabled(False)
        self.btn_stop_cam.setEnabled(False)

    def setup_connections(self):
        self.btn_start_cam.clicked.connect(self.start_camera)
        self.btn_stop_cam.clicked.connect(self.stop_camera)
        self.btn_save_interval.clicked.connect(self.update_processing_interval)

        # UART controls
        self.btn_serial_connect.clicked.connect(self.connect_serial)
        self.btn_serial_disconnect.clicked.connect(self.disconnect_serial)
        self.btn_set_jog.clicked.connect(self.set_jog)
        self.btn_m1_apply.clicked.connect(lambda: self.apply_motor(1))
        self.btn_m2_apply.clicked.connect(lambda: self.apply_motor(2))
        self.btn_m1_left.clicked.connect(lambda: self.jog_motor(1, -1))
        self.btn_m1_right.clicked.connect(lambda: self.jog_motor(1, 1))
        self.btn_m2_left.clicked.connect(lambda: self.jog_motor(2, -1))
        self.btn_m2_right.clicked.connect(lambda: self.jog_motor(2, 1))
        self.btn_m1_stop.clicked.connect(lambda: self.stop_motor(1))
        self.btn_m2_stop.clicked.connect(lambda: self.stop_motor(2))
        self.btn_m1_home.clicked.connect(lambda: self.home_motor(1))
        self.btn_m2_home.clicked.connect(lambda: self.home_motor(2))
        self.btn_m1_goto.clicked.connect(lambda: self.goto_motor(1))
        self.btn_m2_goto.clicked.connect(lambda: self.goto_motor(2))
        self.btn_set_servo.clicked.connect(self.set_servo_angle)
        self.btn_status.clicked.connect(self.read_status)
        for floor, slot, btn in self.slot_buttons:
            btn.clicked.connect(lambda _, f=floor, s=slot: self.move_to_slot(f, s))
        self.btn_show_db.clicked.connect(self.show_database)
        self.btn_delete_plate.clicked.connect(self.delete_plate_prompt)
        self.slot_refresh_timer.timeout.connect(self.update_slot_status_label)
        self.slot_refresh_timer.start()
        self.update_slot_status_label()
        self.pickup_timer.start()
        for btn, m1, m2, label in self.preset_buttons:
            btn.clicked.connect(lambda _, v1=m1, v2=m2, name=label: self.goto_preset(v1, v2, name))
        for btn, m1, m2, label in getattr(self, "send_buttons", []):
            btn.clicked.connect(partial(self.send_vehicle_sequence, m1, m2, label))
        for btn, m1, m2, label in getattr(self, "latch_buttons", []):
            btn.clicked.connect(partial(self.latch_sequence, m1, m2, label))

    def on_models_loaded(self, model_plate, model_char):
        self.model_plate = model_plate
        self.model_char = model_char
        self.models_ready = True
        self.btn_start_cam.setEnabled(True)
        self.status_label.setText("Trạng thái: model đã sẵn sàng. Bấm Mở Camera.")
        logging.info("Load model AI thành công")

    def on_model_load_error(self, error_msg):
        logging.error(f"Lỗi load model AI: {error_msg}")
        QMessageBox.critical(self, "Lỗi", f"Không thể load model AI!\n{error_msg}")
        self.status_label.setText("Trạng thái: lỗi tải model AI")
        self.disable_buttons_initial()

    # ---------- Camera ----------
    def _parse_camera_source(self):
        raw = self.cam_input.text().strip()
        if raw == "":
            return 0
        try:
            return int(raw)
        except ValueError:
            return raw  # treat as path/URL

    def start_camera(self):
        if not self.models_ready:
            QMessageBox.warning(self, "Chưa sẵn sàng", "Model AI chưa sẵn sàng!")
            return
        try:
            source = self._parse_camera_source()
            self.cap = cv2.VideoCapture(source)
            if not self.cap.isOpened():
                QMessageBox.critical(
                    self,
                    "Lỗi",
                    f"Không thể mở camera/nguồn: {source}. Vui lòng kiểm tra kết nối.",
                )
                logging.error(f"Không thể mở camera/nguồn: {source}")
                return

            self.btn_start_cam.setEnabled(False)
            self.btn_stop_cam.setEnabled(True)
            self.timer.start(30)
            self.timer_process.start(self.processing_interval)
            self.status_label.setText("Trạng thái: đang nhận diện biển số...")
            logging.info("Camera đã khởi động")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi khởi động camera: {str(e)}")
            logging.error(f"Lỗi khởi động camera: {str(e)}")

    def stop_camera(self):
        self.timer.stop()
        self.timer_process.stop()
        if self.cap:
            self.cap.release()
            self.cap = None
        self.btn_start_cam.setEnabled(True)
        self.btn_stop_cam.setEnabled(False)
        self.image_label.setText("Camera đã tắt.")
        self.crop_label.clear()
        self.text_label.clear()
        self.status_label.setText("Trạng thái: camera đã dừng")
        logging.info("Camera đã dừng")

    def update_frame(self):
        if self.cap is None:
            return

        ret, frame = self.cap.read()
        if not ret:
            self.image_label.setText("Lỗi khi chụp khung hình.")
            logging.error("Lỗi đọc khung hình từ camera")
            return

        self.latest_frame = frame.copy()
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = img_rgb.shape
        bytes_per_line = ch * w
        qt_img = QImage(img_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pix = QPixmap.fromImage(qt_img)
        self.image_label.setPixmap(pix.scaled(self.image_label.size(), Qt.KeepAspectRatio))

    def process_plate(self):
        if not self.models_ready or self.latest_frame is None:
            return
        if self.plate_thread and self.plate_thread.isRunning():
            return
        frame = self.latest_frame.copy()
        self.plate_thread = PlateProcessThread(self.model_plate, self.model_char, frame)
        self.plate_thread.result_ready.connect(self.on_plate_result)
        self.plate_thread.error.connect(self.on_plate_error)
        self.plate_thread.start()

    def on_plate_result(self, result):
        plate_crop_img = result["plate_crop_img"]
        plate_text = result["plate_text"]
        if plate_crop_img is not None and plate_text:
            self.text_label.setText(plate_text)
            crop_rgb = cv2.cvtColor(plate_crop_img, cv2.COLOR_BGR2RGB)
            qt_crop = QImage(
                crop_rgb.data,
                crop_rgb.shape[1],
                crop_rgb.shape[0],
                crop_rgb.shape[1] * 3,
                QImage.Format_RGB888,
            )
            self.crop_label.setPixmap(QPixmap.fromImage(qt_crop).scaled(self.crop_label.size(), Qt.KeepAspectRatio))
            self.status_label.setText(f"Trạng thái: Đã nhận diện biển số {plate_text}")
            logging.info(f"Biển số: {plate_text}")
            self.handle_plate_detection(plate_text)
        else:
            self.crop_label.clear()
            self.text_label.clear()
            self.status_label.setText("Trạng thái: đang chờ nhận diện biển số...")

    def on_plate_error(self, error_msg):
        logging.error(f"Lỗi xử lý biển số: {error_msg}")
        self.status_label.setText("Trạng thái: Lỗi xử lý biển số")

    def update_processing_interval(self):
        self.processing_interval = self.interval_spinbox.value() * 1000
        if self.timer_process.isActive():
            self.timer_process.setInterval(self.processing_interval)
        logging.info(f"Cập nhật khoảng thời gian xử lý: {self.processing_interval / 1000} giây")
        QMessageBox.information(
            self,
            "Thông báo",
            f"Đã cập nhật khoảng thời gian xử lý thành {self.processing_interval / 1000} giây",
        )


    # ---------- Database ----------
    def ensure_db(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                number TEXT NOT NULL UNIQUE,
                entryTime TEXT,
                exitTime TEXT,
                parked INTEGER DEFAULT 0
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS parking_slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                floor TEXT NOT NULL,
                slot TEXT NOT NULL,
                plate TEXT,
                UNIQUE(floor, slot)
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS pickup_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                floor TEXT,
                slot TEXT,
                created_at TEXT
            )
            """
        )
        conn.commit()
        conn.close()

    def plate_exists(self, plate: str) -> bool:
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM vehicles WHERE number = ?", (plate.upper(),))
        row = cur.fetchone()
        conn.close()
        return row is not None

    def save_plate(self, plate: str):
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            "INSERT OR IGNORE INTO vehicles (number, entryTime, exitTime, parked) VALUES (?, ?, ?, ?)",
            (plate.upper(), now, "", 0),
        )
        conn.commit()
        conn.close()
        return now

    def save_or_update_vehicle(self, plate: str):
        """Insert if missing, otherwise return existing entryTime (or set now)."""
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT entryTime FROM vehicles WHERE number = ?", (plate.upper(),))
        row = cur.fetchone()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if row:
            entry_time = row[0] or now
            cur.execute(
                "UPDATE vehicles SET entryTime=?, exitTime='', parked=1 WHERE number=?",
                (entry_time, plate.upper()),
            )
        else:
            entry_time = now
            cur.execute(
                "INSERT INTO vehicles (number, entryTime, exitTime, parked) VALUES (?, ?, ?, ?)",
                (plate.upper(), entry_time, "", 1),
            )
        conn.commit()
        conn.close()
        return entry_time

    def get_slot_by_plate(self, plate: str):
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT floor, slot FROM parking_slots WHERE plate = ?", (plate.upper(),))
        row = cur.fetchone()
        conn.close()
        if row:
            return row[0], row[1]
        return None

    def find_available_slot(self):
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT floor, slot, plate FROM parking_slots")
        occupied = {(row[0], row[1]): row[2] for row in cur.fetchall()}
        conn.close()
        for slot in self.slot_order:
            if slot not in occupied or not occupied[slot]:
                return slot
        return None

    def assign_slot(self, floor: str, slot: str, plate: str):
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO parking_slots (floor, slot, plate) VALUES (?, ?, ?) "
            "ON CONFLICT(floor, slot) DO UPDATE SET plate=excluded.plate",
            (floor, slot, plate.upper()),
        )
        conn.commit()
        conn.close()

    def generate_qr_ticket(self, plate: str, entry_time: str, floor: str, slot: str):
        ticket_id = f"{plate}_{int(time.time())}"
        qr_dir = Path(__file__).parent / "qrcodes"
        qr_dir.mkdir(exist_ok=True)
        base_url = f"http://{get_local_ip()}:5000"
        url = f"{base_url}/ticket/{ticket_id}"

        # save ticket info to DB table
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id TEXT PRIMARY KEY,
                plate TEXT NOT NULL,
                floor TEXT,
                slot TEXT,
                entry_time TEXT
            )
            """
        )
        cur.execute(
            "INSERT OR REPLACE INTO tickets (id, plate, floor, slot, entry_time) VALUES (?, ?, ?, ?, ?)",
            (ticket_id, plate, floor, slot, entry_time),
        )
        conn.commit()
        conn.close()

        img = qrcode.make(url)
        qr_path = qr_dir / f"{ticket_id}.png"
        img.save(qr_path)
        return ticket_id, qr_path

    def update_slot_status_label(self):
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT floor, slot, plate FROM parking_slots")
        data = {(row[0], row[1]): row[2] for row in cur.fetchall()}
        conn.close()
        lines = []
        for floor in ["Tang 2", "Tang 3"]:
            slot_texts = []
            for s in ["A", "B", "C", "D", "E"]:
                plate = data.get((floor, s))
                slot_texts.append(f"{s}: {plate or 'trong'}")
            lines.append(f"{floor}: " + " | ".join(slot_texts))
        if hasattr(self, "slot_status_label"):
            self.slot_status_label.setPlainText("\n".join(lines))

    def process_pickup_requests(self):
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT id, floor, slot FROM pickup_requests ORDER BY id LIMIT 1")
        row = cur.fetchone()
        if not row:
            conn.close()
            return
        rid, floor, slot = row
        try:
            m1, m2 = self.slot_positions[(floor, slot)]
            self.send_vehicle_sequence(m1, m2, f"{floor}-{slot}")
        except KeyError:
            pass
        cur.execute("DELETE FROM pickup_requests WHERE id=?", (rid,))
        conn.commit()
        conn.close()

    def handle_plate_detection(self, plate_text: str):
        plate_norm = plate_text.strip().upper()
        if not plate_norm or plate_norm == self.last_prompt_plate:
            return
        self.last_prompt_plate = plate_norm
        assigned = self.get_slot_by_plate(plate_norm)
        if assigned:
            floor, slot = assigned
            QMessageBox.information(self, "Đã đăng ký", f"Biển số {plate_norm} đã đăng ký tại {floor} - {slot}.")
            self.status_label.setText(f"Biển {plate_norm} đã ở {floor}-{slot}")
            self.send_vehicle_sequence(*self.slot_positions[(floor, slot)], f"{floor}-{slot}")
            return

        slot = self.find_available_slot()
        if slot is None:
            QMessageBox.warning(self, "Hết chỗ", "Không còn slot trống.")
            return
        floor, sname = slot
        entry_time = self.save_or_update_vehicle(plate_norm)
        self.assign_slot(floor, sname, plate_norm)
        ticket_id, qr_path = self.generate_qr_ticket(plate_norm, entry_time, floor, sname)
        self.update_slot_status_label()
        QMessageBox.information(
            self,
            "Thành công",
            f"Đã gán biển {plate_norm} vào {floor} - {sname}.\nQR: {qr_path.name}",
        )
        self.status_label.setText(f"Đã gán {plate_norm} -> {floor}-{sname}")
        self.send_vehicle_sequence(*self.slot_positions[(floor, sname)], f"{floor}-{sname}")

    def show_database(self):
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT id, number, entryTime, exitTime, parked FROM vehicles ORDER BY id DESC")
        rows = cur.fetchall()
        conn.close()
        if not rows:
            QMessageBox.information(self, "Database", "Chưa có bản ghi.")
            return
        lines = []
        for rid, num, et, xt, pk in rows:
            lines.append(f"{rid}: {num} | entry={et or '-'} | exit={xt or '-'} | parked={pk}")
        QMessageBox.information(self, "Database", "\n".join(lines))

    def delete_plate_prompt(self):
        self.ensure_db()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT plate, floor, slot FROM parking_slots WHERE plate IS NOT NULL")
        rows = cur.fetchall()
        choices = []
        for plate, floor, slot in rows:
            choices.append((plate, floor, slot))
        if not choices:
            conn.close()
            QMessageBox.information(self, "Xóa biển số", "Không có xe đang đậu để xóa.")
            return

        display_items = [f"{p} ({f}-{s})" for p, f, s in choices]
        item, ok = QInputDialog.getItem(self, "Chọn xe để xóa", "Xe đang đậu:", display_items, 0, False)
        if not ok or not item:
            conn.close()
            return
        idx = display_items.index(item)
        plate_norm, floor, slot = choices[idx]

        cur.execute("DELETE FROM vehicles WHERE number = ?", (plate_norm,))
        cur.execute("UPDATE parking_slots SET plate=NULL WHERE plate = ?", (plate_norm,))
        cur.execute("DELETE FROM tickets WHERE plate = ?", (plate_norm,))
        conn.commit()
        conn.close()
        self.update_slot_status_label()
        QMessageBox.information(self, "Xóa", f"Đã xóa biển số {plate_norm} khỏi {floor}-{slot}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LicensePlateDetector()
    window.show()

    def on_exit():
        if window.cap:
            window.cap.release()
        if window.ser:
            try:
                window.ser.close()
            except Exception:
                pass

    app.aboutToQuit.connect(on_exit)
    sys.exit(app.exec_())
