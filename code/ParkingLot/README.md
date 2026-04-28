# 🚗 HỆ THỐNG QUẢN LÝ BÃI ĐỖ XE THÔNG MINH

Một hệ thống hoàn chỉnh để quản lý bãi đỗ xe **tầng tròn** với nhận diện biển số tự động bằng **YOLOv8** và điều khiển hệ thống cơ khí tự động qua **ESP32**.

## 📋 Tính Năng Chính

### 🎥 Nhận Diện Biển Số
- Sử dụng **YOLOv8** để phát hiện biển số xe
- Hỗ trợ nhiều camera (USB, IP, RTSP)
- Lưu ảnh vào database cho audit

### 🅿️ Quản Lý Vị Trí
- **Tầng 1**: Nơi xe vào (không lưu)
- **Tầng 2**: 5 slot
- **Tầng 3**: 5 slot
- Quản lý slot trống/đầy tự động

### 📱 Tương Tác Người Dùng
- **Giao diện web hiện đại**: Flat design, responsive
- **Mã QR**: Tạo QR khi xe vào, quét QR để lấy xe
- **Trang web động**: Hiển thị thông tin khi quét QR

### 🤖 Điều Khiển Tự Động
- **Nâng xe**: Stepper motor 1 (vertical)
- **Di chuyển slot**: Stepper motor 2 (horizontal)
- **Pallet**: Servo MG90S (thò vào/ra)

### 📊 Quản Lý
- Dashboard tổng quan
- Thống kê theo tầng
- Danh sách xe đang đỗ
- Trạng thái thiết bị

### 💾 Lưu Trữ
- **SQLite database** cho tất cả dữ liệu
- Lịch sử hoạt động chi tiết

## 📁 Cấu Trúc Dự Án

```
ParkingLot/
├── app/
│   ├── __init__.py           # Flask app chính
│   ├── models/
│   │   └── database.py       # Database models & operations
│   ├── templates/            # HTML templates
│   │   ├── index.html        # Trang chủ
│   │   ├── dashboard.html    # Dashboard admin
│   │   └── admin_setup.html  # Trang setup
│   ├── static/
│   │   ├── css/style.css     # CSS chính
│   │   └── js/
│   │       ├── main.js       # JavaScript trang chủ
│   │       ├── dashboard.js  # JavaScript dashboard
│   │       └── admin_setup.js # JavaScript admin
│   └── utils/
│       ├── plate_detection.py # YOLOv8 detection module
│       ├── qr_manager.py     # QR code generation
│       └── esp32_controller.py # ESP32 communication
├── esp32/
│   └── parking_lift.ino      # ESP32 firmware
├── weights/                  # YOLOv8 weights
│   └── best.pt              # Pre-trained model
├── qrcodes/                 # Thư mục lưu QR code
├── uploads/                 # Ảnh upload
├── parking.db               # SQLite database
└── requirements.txt         # Python dependencies
```

## 🔧 Cài Đặt

### 1. Yêu Cầu Phần Cứng
- **ESP32** (hoặc tương tự)
- **2 Stepper Motors** + **DRV8825 drivers**
- **Servo MG90S**
- **Webcam** (USB, IP hoặc RTSP)
- **Nguồn**: 5V-12V tùy theo motor

### 2. Cài Đặt Phần Mềm

#### Python Backend
```bash
# Clone/download dự án
cd ParkingLot

# Tạo virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# hoặc
venv\Scripts\activate  # Windows

# Cài dependencies
pip install -r requirements.txt

# YOLOv8 weights đã được train sẵn tại ../train2/weights/best.pt

# Chạy server
python app/__init__.py
```

#### ESP32 Firmware
1. Mở Arduino IDE
2. Cài thư viện:
   - `AsyncTCP`
   - `ESPAsyncWebServer`
   - `AccelStepper`
   - `ESP32Servo`
3. Mở file `esp32/parking_lift.ino`
4. Chỉnh sửa WiFi SSID/Password
5. Upload lên ESP32

## 🚀 Hướng Dẫn Sử Dụng

### Bước 1: Setup Hệ Thống
1. Truy cập `http://localhost:5000/admin/setup`
2. Vào tab "Cài Đặt Chung"
   - Nhập tên bãi đỗ
   - Cấu hình số slot mỗi tầng
3. Vào tab "Camera"
   - Thêm camera (webcam, IP camera, v.v.)
4. Vào tab "Lift"
   - Nhập IP ESP32 cho mỗi tầng
5. Vào tab "Tầng"
   - Calibrate số bước stepper mỗi tầng
   - Calibrate vị trí slot

### Bước 2: Bắt Đầu Nhận Diện
1. Vào tab "Nhận Diện"
2. Nhập đường dẫn weights (mặc định: `weights/best.pt`)
3. Click "Bắt Đầu Nhận Diện"

### Bước 3: Thao Tác
- **Xe vào**: Click "Xe Vào" → Chọn camera → Nhập biển số
- **Lấy xe**: Quét QR hoặc nhập biển số → Click "Lấy Xe"

## 🔌 Kết Nối Phần Cứng

### Pinout ESP32

| Component | GPIO |
|-----------|------|
| Motor 1 STEP | 26 |
| Motor 1 DIR | 27 |
| Motor 2 STEP | 32 |
| Motor 2 DIR | 33 |
| Servo | 14 |
| GND | GND |
| 5V | 5V |

### Sơ Đồ Kết Nối
```
ESP32
├── GPIO 26, 27 → DRV8825 #1 (Motor 1 - Vertical)
├── GPIO 32, 33 → DRV8825 #2 (Motor 2 - Horizontal)
└── GPIO 14 → Servo MG90S (5V riêng, GND chung)

DRV8825 #1, #2
├── VMOT → 12V (hoặc 5V tùy motor)
├── GND → GND chung
├── STEP → ESP32
├── DIR → ESP32
└── Motor A, B → Stepper motor
```

## 🌐 API Routes

### Vehicle Management
- `POST /api/vehicle/checkin` - Xe vào
- `POST /api/retrieve` - Lấy xe
- `GET /api/vehicles/parked` - Danh sách xe đang đỗ

### Camera
- `GET /api/cameras` - Danh sách camera
- `POST /api/cameras` - Thêm camera
- `POST /api/camera/select/<camera_id>` - Chọn camera

### Detection
- `POST /api/detection/start` - Bắt đầu
- `POST /api/detection/detect` - Nhận diện từ frame

### Configuration
- `POST /api/config/parking` - Setup bãi
- `POST /api/config/lift` - Setup lift
- `POST /api/config/floor` - Setup tầng

### Statistics
- `GET /api/statistics` - Thống kê
- `GET /api/devices` - Danh sách thiết bị

## 📊 Database Schema

### parking_config
```
- id, name, total_floors
- parking_spaces_per_floor (JSON)
- entrance_floor
```

### vehicles
```
- id, license_plate
- owner_name, owner_phone
- floor, slot_number
- check_in_time, check_out_time
- qr_code_path
- status (parked/left)
```

### parking_slots
```
- id, floor, slot_number
- is_occupied
- position_x, position_y, position_z
```

### cameras
```
- id, camera_id, camera_name
- location, camera_type, stream_url
- is_active
```

### devices
```
- id, device_id, device_type
- floor, is_connected
- ip_address, port
```

## 🔧 Troubleshooting

### ESP32 không kết nối WiFi
- Kiểm tra SSID/password
- Restart ESP32 (reset button)
- Xem Serial Monitor (baudrate 115200)

### Camera không hoạt động
- Kiểm tra kết nối USB/IP
- Thử chỉ số camera khác (0, 1, 2...)
- Kiểm tra OpenCV hỗ trợ camera đó

### YOLOv8 chậm
- Giảm image resolution
- Sử dụng GPU (nếu có)
- Chạy detection mỗi 2-3 giây thay vì mỗi frame

### Motor chạy không đều
- Giảm speed/acceleration
- Kiểm tra điện áp cấp
- Calibrate lại số bước

## 📝 Ghi Chú

- Default WiFi: `qquochoang` / `quochoang`
- Default Flask port: `5000`
- Default ESP32 web port: `80`
- Database: `parking.db` (SQLite)

## 🤝 Support

Nếu gặp vấn đề, kiểm tra:
1. Serial Monitor của ESP32
2. Console của browser (F12)
3. Flask app logs

## 📄 License

Dự án này được tạo cho mục đích đồ án.

---

**Phát triển bởi: Smart Parking Team**
**Ngày: 2024**
