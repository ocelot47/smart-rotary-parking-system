from datetime import datetime
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QMovie, QPixmap
from PyQt5.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QSpinBox,
    QSizePolicy,
    QLineEdit,
    QSlider,
    QPlainTextEdit,
    QTabWidget,
)


def setup_ui(main_window):
    main_window.slot_inputs = {}
    main_window.slot_buttons = []

    def style_button(btn, color, hover="#148F77"):
        btn.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {color};
                color: white;
                font-weight: bold;
                padding: 10px;
                border: none;
                border-radius: 10px;
            }}
            QPushButton:hover {{
                background-color: {hover};
            }}
        """
        )

    # -------- Home tab: Camera + biển số --------
    home_widget = QWidget()
    home_layout = QVBoxLayout(home_widget)

    logo = QLabel()
    logo.setPixmap(QPixmap("assets/logo.png").scaled(90, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation))
    logo.setAlignment(Qt.AlignCenter)

    title = QLabel("HỆ THỐNG NHẬN DIỆN & ĐỌC BIỂN SỐ XE")
    title.setAlignment(Qt.AlignCenter)
    title.setFont(QFont("Segoe UI", 20, QFont.Bold))
    title.setStyleSheet("color: #154360;")

    main_window.clock_label = QLabel()
    main_window.clock_label.setAlignment(Qt.AlignRight)
    main_window.clock_label.setStyleSheet("font-size: 14px; color: #7f8c8d; padding: 4px 10px;")
    main_window.clock_timer = QTimer()
    main_window.clock_timer.timeout.connect(
        lambda: main_window.clock_label.setText(datetime.now().strftime("%H:%M:%S %d-%m-%Y"))
    )
    main_window.clock_timer.start(1000)

    main_window.image_label = QLabel("Đợi nhận camera để bắt đầu")
    main_window.image_label.setAlignment(Qt.AlignCenter)
    main_window.image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    main_window.image_label.setMinimumSize(320, 200)
    main_window.image_label.setMaximumHeight(320)
    main_window.image_label.setStyleSheet(
        """
        border: 2px solid #5D6D7E;
        background-color: #F0F3F4;
        padding: 10px;
        font-style: italic;
        color: #7F8C8D;
    """
    )

    main_window.crop_label = QLabel("Hình biển số đã cắt")
    main_window.crop_label.setAlignment(Qt.AlignCenter)
    main_window.crop_label.setFixedSize(300, 80)
    main_window.crop_label.setStyleSheet("border: 2px solid #34495E; background-color: white;")

    main_window.text_label = QLabel("")
    main_window.text_label.setAlignment(Qt.AlignCenter)
    main_window.text_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #2C3E50;")

    main_window.status_label = QLabel("Trạng thái: đang chờ camera...")
    main_window.status_label.setAlignment(Qt.AlignCenter)
    main_window.status_label.setStyleSheet("font-size: 16px; color: #1F618D;")

    main_window.cam_input = QLineEdit("0")
    main_window.cam_input.setFixedWidth(120)
    main_window.btn_start_cam = QPushButton("Mở Camera")
    main_window.btn_stop_cam = QPushButton("Tắt Camera")
    main_window.btn_stop_cam.setEnabled(False)
    style_button(main_window.btn_start_cam, "#229954")
    style_button(main_window.btn_stop_cam, "#E74C3C")

    cam_row = QHBoxLayout()
    cam_row.addWidget(QLabel("USB cam index/path:"))
    cam_row.addWidget(main_window.cam_input, stretch=1)
    cam_row.addWidget(main_window.btn_start_cam)
    cam_row.addWidget(main_window.btn_stop_cam)

    main_window.interval_label = QLabel("Đổi thời gian xử lý (s):")
    main_window.interval_spinbox = QSpinBox()
    main_window.interval_spinbox.setRange(1, 60)
    main_window.interval_spinbox.setValue(5)
    main_window.btn_save_interval = QPushButton("Lưu cài đặt")
    style_button(main_window.btn_save_interval, "#16A085")

    interval_row = QHBoxLayout()
    interval_row.addWidget(main_window.interval_label)
    interval_row.addWidget(main_window.interval_spinbox)
    interval_row.addStretch()
    interval_row.addWidget(main_window.btn_save_interval)

    main_window.btn_show_db = QPushButton("Xem database")
    style_button(main_window.btn_show_db, "#1ABC9C")
    main_window.btn_delete_plate = QPushButton("Xóa biển số")
    style_button(main_window.btn_delete_plate, "#E74C3C", "#C0392B")

    status_row = QHBoxLayout()
    status_row.addStretch()
    status_row.addWidget(main_window.status_label)
    status_row.addWidget(main_window.btn_show_db)
    status_row.addWidget(main_window.btn_delete_plate)
    status_row.addStretch()

    # Slot status display
    main_window.slot_status_label = QPlainTextEdit()
    main_window.slot_status_label.setReadOnly(True)
    main_window.slot_status_label.setMaximumHeight(160)
    main_window.slot_status_label.setPlaceholderText("Trạng thái slot tầng 2/3...")

    main_window.loading_label = QLabel()
    main_window.loading_movie = QMovie("assets/loading.gif")
    main_window.loading_label.setMovie(main_window.loading_movie)
    main_window.loading_label.setVisible(False)

    home_layout.addWidget(logo)
    home_layout.addWidget(title)
    home_layout.addWidget(main_window.clock_label)
    home_layout.addLayout(cam_row)
    home_layout.addWidget(main_window.image_label, stretch=1)
    home_layout.addWidget(main_window.crop_label, alignment=Qt.AlignCenter)
    home_layout.addWidget(main_window.text_label)
    home_layout.addLayout(status_row)
    home_layout.addWidget(main_window.slot_status_label)
    home_layout.addLayout(interval_row)
    home_layout.addWidget(main_window.loading_label, alignment=Qt.AlignCenter)
    home_layout.addStretch()

    # -------- Controls tab: UART / Stepper / Servo --------
    control_widget = QWidget()
    control_layout = QVBoxLayout(control_widget)

    main_window.serial_port_edit = QLineEdit("COM20")
    main_window.serial_port_edit.setFixedWidth(140)
    main_window.btn_serial_connect = QPushButton("Kết nối")
    main_window.btn_serial_disconnect = QPushButton("Ngắt")
    main_window.btn_serial_disconnect.setEnabled(False)
    style_button(main_window.btn_serial_connect, "#2980B9")
    style_button(main_window.btn_serial_disconnect, "#7F8C8D")

    main_window.jog_input = QLineEdit("200")
    main_window.jog_input.setFixedWidth(80)
    main_window.btn_set_jog = QPushButton("Set Jog")
    style_button(main_window.btn_set_jog, "#8E44AD")

    main_window.m1_speed_input = QLineEdit("15000")
    main_window.m1_speed_input.setFixedWidth(80)
    main_window.m1_acc_input = QLineEdit("5000")
    main_window.m1_acc_input.setFixedWidth(80)
    main_window.m1_pos_input = QLineEdit("0")
    main_window.m1_pos_input.setFixedWidth(100)

    main_window.m2_speed_input = QLineEdit("1800")
    main_window.m2_speed_input.setFixedWidth(80)
    main_window.m2_acc_input = QLineEdit("1200")
    main_window.m2_acc_input.setFixedWidth(80)
    main_window.m2_pos_input = QLineEdit("0")
    main_window.m2_pos_input.setFixedWidth(100)

    main_window.btn_m1_apply = QPushButton("Apply M1")
    main_window.btn_m1_left = QPushButton("M1 Left")
    main_window.btn_m1_right = QPushButton("M1 Right")
    main_window.btn_m1_stop = QPushButton("M1 Stop")
    main_window.btn_m1_home = QPushButton("M1 Home")
    main_window.btn_m1_goto = QPushButton("M1 Go")

    main_window.btn_m2_apply = QPushButton("Apply M2")
    main_window.btn_m2_left = QPushButton("M2 Left")
    main_window.btn_m2_right = QPushButton("M2 Right")
    main_window.btn_m2_stop = QPushButton("M2 Stop")
    main_window.btn_m2_home = QPushButton("M2 Home")
    main_window.btn_m2_goto = QPushButton("M2 Go")

    for btn in [
        main_window.btn_m1_apply, main_window.btn_m1_left, main_window.btn_m1_right,
        main_window.btn_m1_stop, main_window.btn_m1_home, main_window.btn_m1_goto,
        main_window.btn_m2_apply, main_window.btn_m2_left, main_window.btn_m2_right,
        main_window.btn_m2_stop, main_window.btn_m2_home, main_window.btn_m2_goto,
        main_window.btn_set_jog
    ]:
        style_button(btn, "#34495E", "#2C3E50")

    main_window.servo_slider = QSlider(Qt.Horizontal)
    main_window.servo_slider.setRange(0, 180)
    main_window.servo_slider.setValue(90)
    main_window.btn_set_servo = QPushButton("Set Servo")
    style_button(main_window.btn_set_servo, "#D35400")

    main_window.btn_status = QPushButton("Status")
    style_button(main_window.btn_status, "#27AE60")

    main_window.serial_log = QPlainTextEdit()
    main_window.serial_log.setReadOnly(True)
    main_window.serial_log.setMaximumHeight(200)
    main_window.serial_log.setPlaceholderText("UART log...")

    serial_row1 = QHBoxLayout()
    serial_row1.addWidget(QLabel("UART port:"))
    serial_row1.addWidget(main_window.serial_port_edit)
    serial_row1.addWidget(main_window.btn_serial_connect)
    serial_row1.addWidget(main_window.btn_serial_disconnect)
    serial_row1.addStretch()

    jog_row = QHBoxLayout()
    jog_row.addWidget(QLabel("Jog step:"))
    jog_row.addWidget(main_window.jog_input)
    jog_row.addWidget(main_window.btn_set_jog)
    jog_row.addStretch()

    m1_row = QHBoxLayout()
    m1_row.addWidget(QLabel("M1 speed"))
    m1_row.addWidget(main_window.m1_speed_input)
    m1_row.addWidget(QLabel("acc"))
    m1_row.addWidget(main_window.m1_acc_input)
    m1_row.addWidget(main_window.btn_m1_apply)
    m1_row.addStretch()

    m1_row2 = QHBoxLayout()
    m1_row2.addWidget(QLabel("M1 pos"))
    m1_row2.addWidget(main_window.m1_pos_input)
    m1_row2.addWidget(main_window.btn_m1_goto)
    m1_row2.addWidget(main_window.btn_m1_home)
    m1_row2.addWidget(main_window.btn_m1_left)
    m1_row2.addWidget(main_window.btn_m1_stop)
    m1_row2.addWidget(main_window.btn_m1_right)
    m1_row2.addStretch()

    m2_row = QHBoxLayout()
    m2_row.addWidget(QLabel("M2 speed"))
    m2_row.addWidget(main_window.m2_speed_input)
    m2_row.addWidget(QLabel("acc"))
    m2_row.addWidget(main_window.m2_acc_input)
    m2_row.addWidget(main_window.btn_m2_apply)
    m2_row.addStretch()

    m2_row2 = QHBoxLayout()
    m2_row2.addWidget(QLabel("M2 pos"))
    m2_row2.addWidget(main_window.m2_pos_input)
    m2_row2.addWidget(main_window.btn_m2_goto)
    m2_row2.addWidget(main_window.btn_m2_home)
    m2_row2.addWidget(main_window.btn_m2_left)
    m2_row2.addWidget(main_window.btn_m2_stop)
    m2_row2.addWidget(main_window.btn_m2_right)
    m2_row2.addStretch()

    servo_row = QHBoxLayout()
    servo_row.addWidget(QLabel("Servo angle"))
    servo_row.addWidget(main_window.servo_slider)
    servo_row.addWidget(main_window.btn_set_servo)
    servo_row.addWidget(main_window.btn_status)
    servo_row.addStretch()

    control_layout.addLayout(serial_row1)
    control_layout.addLayout(jog_row)
    control_layout.addLayout(m1_row)
    control_layout.addLayout(m1_row2)
    control_layout.addLayout(m2_row)
    control_layout.addLayout(m2_row2)

    # Preset positions (10 slots)
    # Dùng slot_positions hiện thời để tạo preset và nút gửi xe (tránh lệch dữ liệu)
    def _slot_label(floor: str, slot: str) -> str:
        # floor "Tang 2" -> "T2"
        suffix = floor.split()[-1]
        return f"T{suffix}-{slot}"

    preset_layout = QVBoxLayout()
    preset_layout.addWidget(QLabel("Đi đến vị trí (microsteps):"))
    main_window.preset_buttons = []
    for floor, slot in main_window.slot_order:
        pos = main_window.slot_positions.get((floor, slot))
        if not pos:
            continue
        m1, m2 = pos
        label = _slot_label(floor, slot)
        row = QHBoxLayout()
        btn = QPushButton(f"Đi {label}")
        style_button(btn, "#7D3C98", "#6C3483")
        row.addWidget(btn)
        row.addWidget(QLabel(f"M1={m1}"))
        row.addWidget(QLabel(f"M2={m2}"))
        row.addStretch()
    preset_layout.addLayout(row)
    main_window.preset_buttons.append((btn, m1, m2, label))

    send_layout = QVBoxLayout()
    send_layout.addWidget(QLabel("Gửi xe đến vị trí:"))
    main_window.send_buttons = []
    for floor, slot in main_window.slot_order:
        pos = main_window.slot_positions.get((floor, slot))
        if not pos:
            continue
        m1, m2 = pos
        label = _slot_label(floor, slot)
        row = QHBoxLayout()
        btn = QPushButton(f"Gửi xe {label}")
        style_button(btn, "#148F77", "#117A65")
        row.addWidget(btn)
        row.addWidget(QLabel(f"M1={m1}"))
        row.addWidget(QLabel(f"M2={m2}"))
        row.addStretch()
        send_layout.addLayout(row)
        main_window.send_buttons.append((btn, m1, m2, label))

    latch_layout = QVBoxLayout()
    latch_layout.addWidget(QLabel("Điều khiển lẫy tại vị trí:"))
    main_window.latch_buttons = []
    for floor, slot in main_window.slot_order:
        pos = main_window.slot_positions.get((floor, slot))
        if not pos:
            continue
        m1, m2 = pos
        label = _slot_label(floor, slot)
        row = QHBoxLayout()
        btn = QPushButton(f"Lẫy {label}")
        style_button(btn, "#5D6D7E", "#4A5864")
        row.addWidget(btn)
        row.addWidget(QLabel(f"M1={m1}"))
        row.addWidget(QLabel(f"M2={m2}"))
        row.addStretch()
        latch_layout.addLayout(row)
        main_window.latch_buttons.append((btn, m1, m2, label))

    control_layout.addLayout(preset_layout)
    control_layout.addLayout(send_layout)
    control_layout.addLayout(latch_layout)
    control_layout.addLayout(servo_row)
    control_layout.addWidget(main_window.serial_log)

    # -------- Tabs --------
    tab_widget = QTabWidget()
    tab_widget.addTab(home_widget, "Trang chủ (Camera)")
    tab_widget.addTab(control_widget, "Điều khiển UART")

    root_layout = QVBoxLayout()
    root_layout.addWidget(tab_widget)
    main_window.setLayout(root_layout)
    main_window.setStyleSheet(
        """
        QWidget {
            background-color: #FBFCFC;
            font-family: "Segoe UI";
            font-size: 14px;
        }
        QLabel {
            color: #2C3E50;
        }
    """
    )
