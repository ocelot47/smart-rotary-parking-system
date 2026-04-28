import time

import serial
from PyQt5.QtCore import QEventLoop, QTimer
from PyQt5.QtWidgets import QMessageBox


class MotionControlMixin:
    def init_motion_control(self):
        self.m1_zeroed = False
        self.axis_active = None
        self.motion_guard_ms = 2000
        self.axis_release_timer = QTimer()
        self.axis_release_timer.setSingleShot(True)
        self.axis_release_timer.timeout.connect(self._auto_release_axis)
        self.axis_release_target = None

    # ---------- Serial / ESP32 ----------
    def log_serial(self, text: str):
        self.serial_log.appendPlainText(text)
        self.serial_log.verticalScrollBar().setValue(self.serial_log.verticalScrollBar().maximum())

    def _wait_ms(self, ms: int):
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec_()

    def _is_axis_idle(self, axis: str, text: str) -> bool:
        tokens_idle = ["idle", "ready", "done", "complete", "stopped"]
        axis_tokens = [axis.lower(), axis.upper(), axis[-1]]
        return any(t in text for t in tokens_idle) and any(t in text for t in axis_tokens)

    def _is_axis_busy(self, axis: str, text: str) -> bool:
        tokens_busy = ["busy", "running", "moving"]
        axis_tokens = [axis.lower(), axis.upper(), axis[-1]]
        return any(t in text for t in tokens_busy) and any(t in text for t in axis_tokens)

    def wait_for_axis_idle(self, axis: str, timeout: float = 60.0, poll_s: float = 0.2) -> bool:
        start = time.time()
        while time.time() - start < timeout:
            resp = self.send_cmd("STATUS")
            text = (resp or "").lower()
            if self._is_axis_idle(axis, text):
                return True
            if not self._is_axis_busy(axis, text):
                # no info, keep polling
                pass
            time.sleep(poll_s)
        self.log_serial(f"Timeout waiting {axis} idle")
        return False

    def _move_and_wait(self, axis: str, cmd: str, timeout: float = 60.0) -> bool:
        if not self._reserve_axis(axis):
            return False
        self.send_cmd(cmd)
        ok = self.wait_for_axis_idle(axis, timeout=timeout)
        self._release_axis(axis)
        return ok

    def _reserve_axis(self, axis: str, hold_ms: int = 0) -> bool:
        return True

    def _release_axis(self, axis: str):
        return None

    def _auto_release_axis(self):
        if self.axis_release_target and self.axis_active == self.axis_release_target:
            self.axis_active = None
        self.axis_release_target = None

    def _handle_serial_line(self, line: str):
        if not line:
            return
        lower = line.lower()
        if "limit" in lower or "g17" in lower:
            self.mark_m1_zeroed(line)

    def mark_m1_zeroed(self, line: str = ""):
        self.m1_zeroed = True
        self.axis_active = None
        self.axis_release_timer.stop()
        self.axis_release_target = None
        note = "Trang thai: M1 o moc 0 (cong tac hanh trinh)."
        if line:
            note = f"{note} Tin hieu: {line}"
        self.status_label.setText(note)
        self.log_serial(note)

    def connect_serial(self):
        port = self.serial_port_edit.text().strip()
        if not port:
            QMessageBox.warning(self, "Thiếu thông tin", "Nhập tên cổng COM (ví dụ COM5).")
            return
        try:
            self.ser = serial.Serial(port, 115200, timeout=1)
            self.btn_serial_connect.setEnabled(False)
            self.btn_serial_disconnect.setEnabled(True)
            self.log_serial(f"Connected to {port}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không mở được cổng {port}: {e}")
            self.log_serial(f"Error open {port}: {e}")
            self.ser = None

    def disconnect_serial(self):
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
        self.ser = None
        self.btn_serial_connect.setEnabled(True)
        self.btn_serial_disconnect.setEnabled(False)
        self.log_serial("Disconnected")

    def ensure_serial(self):
        if self.ser and self.ser.is_open:
            return True
        QMessageBox.warning(self, "Chưa kết nối", "Vui lòng kết nối UART (COM).")
        return False

    def send_cmd(self, cmd: str, expect_reply: bool = True):
        if not self.ensure_serial():
            return None
        try:
            self.ser.write((cmd.strip() + "\n").encode("ascii"))
            self.log_serial(f"> {cmd}")
            if expect_reply:
                resp = self.ser.readline().decode(errors="ignore").strip()
                if resp:
                    self.log_serial(f"< {resp}")
                    self._handle_serial_line(resp)
                return resp
        except Exception as e:
            self.log_serial(f"Serial error: {e}")
        return None

    def set_jog(self):
        val = self.jog_input.text().strip()
        if not val.isdigit():
            QMessageBox.warning(self, "Giá trị không hợp lệ", "Jog phải là số nguyên dương.")
            return
        self.send_cmd(f"SETJOG {val}")

    def apply_motor(self, motor: int):
        speed = self.m1_speed_input.text() if motor == 1 else self.m2_speed_input.text()
        acc = self.m1_acc_input.text() if motor == 1 else self.m2_acc_input.text()
        try:
            float(speed)
            float(acc)
        except ValueError:
            QMessageBox.warning(self, "Giá trị không hợp lệ", "Speed/acc phải là số.")
            return
        axis = "m1" if motor == 1 else "m2"
        if not self._reserve_axis(axis, hold_ms=self.motion_guard_ms):
            return
        self.send_cmd(f"SETSA {motor} {speed} {acc}")

    def jog_motor(self, motor: int, direction: int):
        axis = "m1" if motor == 1 else "m2"
        if not self._reserve_axis(axis, hold_ms=self.motion_guard_ms):
            return
        self.send_cmd(f"JOG {motor} {direction}")

    def stop_motor(self, motor: int):
        self.send_cmd(f"STOP {motor}")

    def home_motor(self, motor: int):
        axis = "m1" if motor == 1 else "m2"
        if not self._reserve_axis(axis, hold_ms=self.motion_guard_ms):
            return
        self.send_cmd(f"HOME {motor}")

    def goto_motor(self, motor: int):
        pos = self.m1_pos_input.text() if motor == 1 else self.m2_pos_input.text()
        try:
            int(pos)
        except ValueError:
            QMessageBox.warning(self, "Giá trị không hợp lệ", "Position phải là số nguyên.")
            return
        axis = "m1" if motor == 1 else "m2"
        if not self._reserve_axis(axis, hold_ms=self.motion_guard_ms):
            return
        self.send_cmd(f"GOTO {motor} {pos}")

    def set_servo_angle(self):
        angle = self.servo_slider.value()
        if not self._reserve_axis("servo", hold_ms=self.motion_guard_ms):
            return
        self.send_cmd(f"SERVO {angle}")

    def goto_preset(self, m1_steps: int, m2_steps: int, name: str):
        if not self._reserve_axis("m1", hold_ms=self.motion_guard_ms):
            return
        self.send_cmd(f"GOTO 1 {m1_steps}")
        QTimer.singleShot(
            self.motion_guard_ms,
            lambda: self._finish_goto_preset(m2_steps, name),
        )
        self.status_label.setText(f"Trạng thái: di chuyển đến {name} (M1={m1_steps}, M2={m2_steps})")

    def _finish_goto_preset(self, m2_steps: int, name: str):
        if not self._reserve_axis("m2", hold_ms=self.motion_guard_ms):
            return
        self.send_cmd(f"GOTO 2 {m2_steps}")
        self.status_label.setText(f"Trạng thái: M2 di chuyển preset {name} (M2={m2_steps})")

    def servo_sweep(self, start: int, end: int, step: int = 10, delay_s: float = 0.05):
        if not self._reserve_axis("servo"):
            return
        if not self.ensure_serial():
            self._release_axis("servo")
            return
        if start < end:
            rng = range(start, end + 1, abs(step))
        else:
            rng = range(start, end - 1, -abs(step))
        for a in rng:
            self.send_cmd(f"SERVO {a}", expect_reply=False)
            time.sleep(delay_s)
        self._release_axis("servo")

    def send_vehicle_sequence(self, m1_steps: int, m2_steps: int, name: str):
        if not self.ensure_serial():
            return
        self.status_label.setText(f"Trạng thái: gửi xe tới {name} (M1={m1_steps}, M2={m2_steps})")
        self.servo_sweep(180, 0)  # servo 180 -> 0
        self._wait_ms(1000)  # chờ 1s nhưng vẫn xử lý Qt
        self.send_cmd("GOTO 1 2000")  # M1 lên 1000
        self._wait_ms(1000)  # chờ 1s nhưng vẫn xử lý Qt
        self.servo_sweep(0, 180)  # servo 0 -> 180
        self.send_cmd(f"GOTO 1 {m1_steps}")  # tới tầng
        self.send_cmd(f"GOTO 2 {m2_steps}")  # tới ô
        self._wait_ms(4000)  # chờ 4s nhưng vẫn xử lý Qt
        self.servo_sweep(180, 0)  # servo 180 -> 0
        self._wait_ms(1000)  # chờ 1s nhưng vẫn xử lý Qt
        self.send_cmd(f"GOTO 1 {max(m1_steps - 2000, 0)}")  # M1 giảm 1000
        self._wait_ms(1000)  # chờ 1s nhưng vẫn xử lý Qt
        self.servo_sweep(0, 180)  # servo 0 -> 180
        self.send_cmd("GOTO 1 0")
        self.send_cmd("GOTO 2 0")
        self.status_label.setText(f"Trạng thái: đã gửi xe tới {name}")

    def latch_sequence(self, m1_steps: int, m2_steps: int, name: str):
        if not self.ensure_serial():
            return
        self.status_label.setText(f"Trạng thái: lẫy tại {name} (M1={m1_steps}, M2={m2_steps})")
        target_m1 = max(m1_steps - 2000, 0)
        self.send_cmd(f"GOTO 1 {target_m1}")  # tới vị trí m1_steps - 2000
        self.send_cmd(f"GOTO 2 {m2_steps}")  # tới ô
        self._wait_ms(4000)
        self.servo_sweep(180, 0)  # servo 180 -> 0
        self._wait_ms(1000)  # chờ 1s nhưng vẫn xử lý Qt
        self.send_cmd(f"GOTO 1 {max(m1_steps + 2000, 0)}")  # M1 giảm 1000
        self._wait_ms(1000)  # chờ 1s nhưng vẫn xử lý Qt
        self.servo_sweep(0, 180)# servo 180 -> 0
        self._wait_ms(2000)  # chờ 1s nhưng vẫn xử lý Qt
        self.send_cmd("GOTO 1 2000")
        self.send_cmd("GOTO 2 0")
        self._wait_ms(3000)
        self.servo_sweep(180, 0)  # servo 180 -> 0
        self._wait_ms(1000)
        self.send_cmd("GOTO 1 0")
        self.servo_sweep(0, 180)# servo 180 -> 
        self._wait_ms(1000)  # chờ 1s nhưng vẫn xử lý Qt
        self.status_label.setText(f"Trạng thái: đã lẫy tại {name}")

    def run_parking_sequence(self, floor: str, slot: str):
        pos = self.slot_positions.get((floor, slot))
        if not pos:
            return
        if not self.ensure_serial():
            return

        target_m1, target_m2 = pos
        self.status_label.setText(f"Trang thai: di chuyen toi {floor} - {slot}")
        self.servo_sweep(180, 0)  # hạ servo mở đường
        self.send_cmd("GOTO 1 1000")  # hạ trụ M1
        self.send_cmd(f"GOTO 1 {target_m1}")  # nâng M1 lên vị trí tầng
        self.send_cmd(f"GOTO 2 {target_m2}")  # xoay M2 tới ô
        self.servo_sweep(180, 0)  # mở servo đẩy xe
        self.send_cmd(f"GOTO 1 {max(target_m1 - 1000, 0)}")  # hạ nhẹ M1
        self.servo_sweep(0, 180)  # thu servo
        self.status_label.setText(f"Trang thai: da toi {floor} - {slot}")

    def read_status(self):
        resp = self.send_cmd("STATUS")
        if resp:
            try:
                more = self.ser.read_all().decode(errors="ignore")
                if more:
                    for line in more.strip().splitlines():
                        self.log_serial(f"< {line}")
                        self._handle_serial_line(line)
            except Exception:
                pass

    def move_to_slot(self, floor: str, slot: str):
        key = (floor, slot)
        if key not in self.slot_inputs:
            return
        height_spin, rotate_spin = self.slot_inputs[key]
        h = height_spin.value()
        r = rotate_spin.value()
        self.send_cmd(f"GOTO 1 {h}")
        self.send_cmd(f"GOTO 2 {r}")
        self.status_label.setText(f"Trạng thái: gửi lệnh {floor} - {slot} (H={h}, R={r})")
