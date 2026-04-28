# 🚀 QUICK START - Hướng Dẫn Nhanh

## ⏰ 5 Phút Để Chạy

### Bước 1: Cài Đặt Dependencies (Lần Đầu)
```bash
install.bat
```
Chờ đến khi xong. Cần 2-3 phút.

### Bước 2: Chạy Hệ Thống
```bash
run_gui.bat
```

Sẽ hiện:
1. ✅ Flask server khởi động (port 5000)
2. ✅ GUI Tkinter mở ra

### Bước 3: Sử Dụng

#### 🎮 GUI (Máy Tính)
```
http://localhost:5000 (tự động mở)
```

Tabs:
- **📊 Dashboard** - Xem thống kê
- **🚗 Xe Đang Đỗ** - Quản lý xe
- **🛗 Điều Khiển Lift** - Điều khiển motor & servo
- **📷 Camera & Detection** - YOLOv8
- **⚙️ Cài Đặt** - Cấu hình IP ESP32

#### 🌐 Web (Người Dùng)
```
http://localhost:5000
```
- Quét QR hoặc nhập biển số
- Xem tầng/slot
- Bấm "Lấy Xe"

---

## 📋 Danh Sách Tệp

```
ParkingLot/
├── 📄 gui_app.py           ← GUI Tkinter chính
├── 📄 run.py               ← Flask server entry point
├── 📄 run.bat              ← Chạy server
├── 📄 run_gui.bat          ← Chạy cả GUI + Server ⭐
├── 📄 install.bat          ← Cài đặt dependencies (lần đầu)
├── 📄 requirements.txt      ← Danh sách thư viện
├── 📄 README_GUI.md        ← Hướng dẫn chi tiết
├── 📄 QUICK_START.md       ← File này
├── 📁 app/
│   ├── 📄 __init__.py      ← Flask app + API
│   ├── 📁 models/
│   │   └── 📄 database.py  ← SQLite database
│   ├── 📁 utils/
│   │   ├── 📄 plate_detection.py    ← YOLOv8
│   │   ├── 📄 qr_manager.py         ← QR codes
│   │   └── 📄 esp32_controller.py   ← ESP32 control
│   ├── 📁 templates/
│   │   ├── 📄 index.html      ← Web user interface
│   │   ├── 📄 dashboard.html  ← Admin dashboard
│   │   └── 📄 admin_setup.html
│   └── 📁 static/
│       ├── 📁 css/
│       ├── 📁 js/
│       └── 📁 images/
├── 📁 esp32/
│   └── 📄 parking_lift.ino  ← ESP32 firmware
└── 📁 uploads/
    └── (temp files)
```

---

## 🎯 Các Lệnh Thường Dùng

### Chỉ Chạy Server (không cần GUI)
```bash
run.bat
```
Truy cập: http://localhost:5000

### Chỉ Chạy GUI (server đã chạy)
```bash
python gui_app.py
```

### Xóa Database & Reset
```bash
# Windows
del parking.db
# Linux/Mac
rm parking.db
```
Rồi chạy lại để khởi tạo mới.

---

## 🔧 Cấu Hình ESP32

Trong file `app/config.py`:
```python
ESP32_LIFT_IP_2 = "192.168.1.100"  # Tầng 2
ESP32_LIFT_IP_3 = "192.168.1.101"  # Tầng 3
```

Hoặc cập nhật trong GUI → ⚙️ Cài Đặt

---

## 🚨 Lỗi Thường Gặp

### ❌ "Port 5000 already in use"
```bash
# Windows
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

### ❌ "Module not found"
```bash
pip install -r requirements.txt
```

### ❌ "Permission denied" (Linux)
```bash
chmod +x run_gui.bat
./run_gui.bat
```

### ❌ "ESP32 not reachable"
```bash
# Kiểm tra ping
ping 192.168.1.100

# Kiểm tra trong GUI → ⚙️ Cài Đặt
# Cập nhật đúng IP
```

---

## 📱 Web Interface Quick Reference

### URL: http://localhost:5000

**API Endpoints:**
```
GET  /                              # Trang chủ
GET  /api/vehicles/parked           # Danh sách xe đang đỗ
GET  /api/vehicle/search?plate=XXX  # Tìm xe
GET  /api/statistics                # Thống kê
POST /api/retrieve                  # Lấy xe
POST /api/move_to_floor             # Di chuyển lift
GET  /api/servo?angle=180           # Điều khiển servo
POST /api/detection/start           # Bắt đầu detection
```

---

## 📊 Database Commands

### Xem xe đang đỗ
```sql
SELECT license_plate, floor, slot_number FROM vehicles WHERE status='parked';
```

### Xem lịch sử
```sql
SELECT * FROM activities ORDER BY timestamp DESC LIMIT 10;
```

### Reset database
```sql
DELETE FROM vehicles;
DELETE FROM parking_slots;
```

---

## ✅ Checklist Trước Khi Chạy

- [ ] Python 3.8+ cài đặt
- [ ] WiFi có internet
- [ ] ESP32 kết nối WiFi (nếu có)
- [ ] Không có ứng dụng khác chạy port 5000
- [ ] Camera USB kết nối (nếu dùng detection)

---

## 🎓 Tìm Hiểu Thêm

- **GUI Tkinter**: Xem `gui_app.py` dòng 1-100
- **Flask API**: Xem `app/__init__.py` dòng 100-200
- **Database**: Xem `app/models/database.py`
- **Detection**: Xem `app/utils/plate_detection.py`
- **ESP32**: Xem `esp32/parking_lift.ino`

---

**Phiên Bản**: 1.0  
**Trạng Thái**: ✅ Sẵn Sàng
