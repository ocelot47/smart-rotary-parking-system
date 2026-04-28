"""
Tệp cấu hình cho hệ thống bãi đỗ xe
"""

# ===== FLASK CONFIG =====
DEBUG = True
HOST = '0.0.0.0'
PORT = 5000

# ===== DATABASE =====
DATABASE_PATH = 'parking.db'

# ===== YOLOV8 WEIGHTS =====
YOLO_WEIGHTS = '../train2/weights/best.pt'

# ===== UPLOAD & STORAGE =====
UPLOAD_FOLDER = 'uploads'
QRCODE_FOLDER = 'qrcodes'
MAX_UPLOAD_SIZE = 16 * 1024 * 1024  # 16MB

# ===== PARKING CONFIG =====
PARKING_NAME = "Bãi Đỗ Xe Tầng Tròn"
TOTAL_FLOORS = 3
# [Tầng 1, Tầng 2, Tầng 3]
# Tầng 1 = 0 (chỉ là entrance)
# Tầng 2, 3 = số slot
SLOTS_PER_FLOOR = [0, 5, 5]

# ===== CAMERAS =====
DEFAULT_CAMERAS = [
    {
        'id': 'camera_0',
        'name': 'Webcam Mặc Định',
        'source': 0,
        'type': 'usb'
    }
]

# ===== LIFTS CONFIG =====
LIFT_CONFIG = {
    2: {
        'ip': '192.168.1.100',
        'port': 80,
        'steps_to_floor': 2000,
        'slot_positions': {
            1: 500,
            2: 1000,
            3: 1500,
            4: 2000,
            5: 2500
        }
    },
    3: {
        'ip': '192.168.1.101',
        'port': 80,
        'steps_to_floor': 4000,
        'slot_positions': {
            1: 500,
            2: 1000,
            3: 1500,
            4: 2000,
            5: 2500
        }
    }
}

# ===== ESP32 STEPPER CONFIG =====
STEPPER_CONFIG = {
    'motor1': {
        'max_speed': 2000,
        'acceleration': 1500,
        'microsteps': 32
    },
    'motor2': {
        'max_speed': 1800,
        'acceleration': 1200,
        'microsteps': 32
    }
}

# ===== SERVO CONFIG =====
SERVO_CONFIG = {
    'deployed_angle': 180,
    'retracted_angle': 0,
    'default_angle': 90
}

# ===== LOGGING =====
LOG_LEVEL = 'INFO'
LOG_FILE = 'parking_system.log'

# ===== TIMEOUT =====
ESP32_TIMEOUT = 5.0
VEHICLE_RETRIEVAL_TIMEOUT = 60  # seconds
DETECTION_INTERVAL = 1.0  # seconds

# ===== QR CODE =====
QR_CODE_SIZE = 10  # box size in pixels
QR_BORDER = 4  # border size

# ===== API =====
API_TIMEOUT = 10
MAX_RETRIES = 3
