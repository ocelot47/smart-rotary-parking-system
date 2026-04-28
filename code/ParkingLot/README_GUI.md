# 🚗 HỆ THỐNG QUẢN LÝ BÃI ĐỖ XE THÔNG MINH

## 📋 Cấu Trúc Hệ Thống

```
Máy Tính (Windows 10/11)
├── GUI Tkinter (gui_app.py)
│   ├── Dashboard: Thống kê, tình trạng tầng
│   ├── Quản Lý Xe: Danh sách, tìm kiếm
│   ├── Điều Khiển Lift: Di chuyển, servo
│   ├── Camera & Detection: YOLOv8 nhận diện
│   └── Cài Đặt: Cấu hình hệ thống
│
└── Flask Server (run.py)
    ├── Database SQLite: parking.db
    ├── Web User Interface: /
    ├── API Endpoints: /api/*
    └── Giao tiếp ESP32: HTTP requests
        ├── ESP32 Tầng 2: 192.168.1.100 (port 80)
        └── ESP32 Tầng 3: 192.168.1.101 (port 80)
```

## 🚀 Cách Chạy

### 1️⃣ Cài Đặt Thư Viện
```bash
cd ParkingLot
pip install -r requirements.txt
```

### 2️⃣ Chạy Hệ Thống Hoàn Chỉnh (GUI + Server)
```bash
run_gui.bat
```

Hoặc chạy riêng:
- **Chỉ Flask Server**: `python run.py` hoặc `run.bat`
- **Chỉ GUI**: `python gui_app.py` (cần server chạy trước)

### 3️⃣ Truy Cập Web User
```
http://localhost:5000
```
- Người dùng quét QR → Nhập biển số → Lấy xe

## 📱 GUI Tkinter Features

### 1. Dashboard
```
┌─────────────────────────────────────┐
│ 🚗 HỆ THỐNG QUẢN LÝ BÃI ĐỖ XE     │
├─────────────────────────────────────┤
│ 📊 Dashboard                        │
├─────────────────────────────────────┤
│ 🚗 Xe Đang Đỗ: 23          🅿️  Slot Trống: 12  │
│ ✓  Xe Đã Rời: 45                   │
├─────────────────────────────────────┤
│ Tầng 2: 3/5 [████░░░░░░░]          │
│ Tầng 3: 5/5 [███████████]          │
└─────────────────────────────────────┘
```

### 2. Quản Lý Xe
- ✅ Danh sách tất cả xe đang đỗ
- 🔍 Tìm kiếm theo biển số
- 🗑️ Xóa/Lấy xe ra

### 3. Điều Khiển Lift
```
┌─────────────────────────────────────┐
│ 🛗 Điều Khiển Lift                 │
├─────────────────────────────────────┤
│ Chọn Tầng:  ◉ Tầng 2  ◯ Tầng 3   │
│ Chọn Slot: [1] (1-5)               │
├─────────────────────────────────────┤
│ 🚀 Thò Ra      🔄 Rút Vào          │
│ ⬆️  Di Chuyển                      │
├─────────────────────────────────────┤
│ Status: Sẵn sàng                   │
└─────────────────────────────────────┘
```

### 4. Camera & Detection
- 📷 Chọn camera USB/IP
- ▶️ Bắt đầu YOLOv8 detection
- 📊 Xem log nhận diện

### 5. Cài Đặt
- Tên bãi đỗ
- IP ESP32 Tầng 2 & 3
- Cấu hình parking spaces

## 🔌 Cấu Hình ESP32

### Hardware
```
ESP32 Dev Kit
├── Motor 1 (Vertical):    GPIO 26(STEP), 27(DIR)
├── Motor 2 (Horizontal):  GPIO 32(STEP), 33(DIR)
└── Servo MG90S (Pallet):  GPIO 14

DRV8825 Stepper Driver
├── VDD ← +5V
├── GND ← GND
└── ENABLE ← GND (always on)
```

### WiFi Configuration
Sửa trong `esp32/parking_lift.ino`:
```cpp
const char* ssid = "YOUR_WIFI_NAME";
const char* password = "YOUR_WIFI_PASSWORD";
```

### IP Assignment
```
Tầng 2: 192.168.1.100
Tầng 3: 192.168.1.101
```

Cập nhật trong GUI Cài Đặt hoặc `config.py`

## 📡 ESP32 API Endpoints

### /setSA - Cài Đặt Speed & Acceleration
```bash
GET http://192.168.1.100/setSA?speed=5000&accel=10000
```

### /moveToFloor - Di Chuyển Đến Tầng
```bash
GET http://192.168.1.100/moveToFloor?floor=2
```

### /servo - Điều Khiển Servo
```bash
GET http://192.168.1.100/servo?angle=0       # Rút vào
GET http://192.168.1.100/servo?angle=180     # Thò ra
```

### /status - Lấy Trạng Thái
```bash
GET http://192.168.1.100/status
```

## 🗄️ Database Schema

### vehicles (Xe)
```
id, license_plate, owner_name, floor, slot_number, 
check_in_time, status, notes
```

### parking_slots (Slots)
```
id, floor, slot_number, status, vehicle_id
```

### activities (Nhật Ký)
```
id, vehicle_id, action, timestamp, details
```

## 🎯 Workflow Cơ Bản

### Quá trình Lấy Xe
1. Người dùng vào http://localhost:5000
2. Quét QR hoặc nhập biển số
3. Hệ thống tìm xe trong database
4. Hiển thị: Tầng, Slot, Giờ vào
5. Người dùng bấm "Lấy Xe"
6. GUI nhận yêu cầu → Gửi lệnh đến ESP32
7. ESP32 điều khiển motor di chuyển đến slot
8. Servo thò ra pallet để người dùng lấy xe
9. Servo rút vào, motor di chuyển về vị trí ban đầu
10. Database cập nhật trạng thái xe: "left"

## 🔧 Troubleshooting

### Problem: "Connection refused"
```
✓ Kiểm tra Flask server đang chạy: http://localhost:5000
✓ Firewall cho phép port 5000
```

### Problem: "ESP32 không kết nối"
```
✓ Ping: ping 192.168.1.100
✓ Kiểm tra IP trong GUI Cài Đặt
✓ Upload firmware mới lên ESP32
✓ Kiểm tra WiFi connection
```

### Problem: "Detection không chạy"
```
✓ Kiểm tra camera: ls /dev/video* (Linux) hoặc Device Manager (Windows)
✓ Cài đặt OpenCV: pip install --upgrade opencv-python
✓ Weights file: train2/weights/best.pt (kiểm tra đường dẫn)
```

### Problem: "Database Error"
```
✓ Xóa parking.db và chạy lại
✓ Kiểm tra quyền ghi folder
```

## 📊 Logs & Monitoring

### Flask Server Logs
```
Hiển thị tại console khi chạy run.py
```

### GUI Logs
```
Xem trong tab "Camera & Detection" → Nhật Ký
```

### Database Logs
```
Tất cả hành động ghi trong bảng `activities`
Truy vấn: SELECT * FROM activities ORDER BY timestamp DESC;
```

## 🛠️ Phát Triển Thêm

### Thêm Chức Năng Mới

#### 1. Thêm Route API
```python
# app/__init__.py
@app.route('/api/my_feature', methods=['POST'])
def my_feature():
    data = request.json
    # ...
    return jsonify({'success': True})
```

#### 2. Thêm GUI Control
```python
# gui_app.py
def tab_my_feature(self):
    frame = ttk.Frame(self.notebook)
    self.notebook.add(frame, text="🔧 My Feature")
    # ... add buttons, labels, etc
```

#### 3. Gọi API từ GUI
```python
result = self.api_call('/api/my_feature', 'POST', {'data': value})
```

## 📝 Configuration Files

### config.py
```python
YOLO_WEIGHTS = '../train2/weights/best.pt'
PARKING_NAME = 'Bãi Đỗ Xe Tầng Tròn'
TOTAL_FLOORS = 3
PARKING_SPACES_PER_FLOOR = [0, 5, 5]
ESP32_LIFT_IP_2 = '192.168.1.100'
ESP32_LIFT_IP_3 = '192.168.1.101'
```

## 📚 Tham Khảo

- Flask: https://flask.palletsprojects.com/
- Tkinter: https://docs.python.org/3/library/tkinter.html
- YOLOv8: https://github.com/ultralytics/ultralytics
- ESP32: https://www.espressif.com/

---

**Phiên Bản**: 1.0  
**Ngày Cập Nhật**: 2025-12-24  
**Trạng Thái**: ✅ Hoạt Động
