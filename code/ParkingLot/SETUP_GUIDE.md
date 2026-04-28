# 📖 HƯỚNG DẪN SETUP BÃI ĐỖ XE THÔNG MINH

## 🎯 Bước 1: Chuẩn Bị Phần Cứng

### 1.1 Danh Sách Linh Kiện
- [ ] 1x ESP32 DevKit
- [ ] 2x Stepper Motor NEMA17 (1.8°, 1.5A)
- [ ] 2x DRV8825 Stepper Driver
- [ ] 1x Servo MG90S
- [ ] 1x Webcam USB hoặc IP Camera
- [ ] Nguồn 12V 3A (cho stepper) + 5V 2A (cho servo)
- [ ] Breadboard + dây kết nối
- [ ] Máy tính (Linux/Mac/Windows)

### 1.2 Lắp Ráp Cơ Khí
1. **Motor 1 (Nâng hạ - Vertical)**
   - Kết nối screw hoặc belt drive
   - Gears để tăng torque
   - Limit switches (tùy chọn)

2. **Motor 2 (Di chuyển - Horizontal)**
   - Lắp trên frame ngang tầng
   - Belt/chain drive để di chuyển pallet
   - Rails để ổn định

3. **Servo + Pallet**
   - Servo điều khiển thanh pallet
   - 0°: Rút vào (ô tô nằm yên)
   - 180°: Thò ra (nâng ô tô)

### 1.3 Sơ Đồ Kết Nối

```
┌─────────────────────────────────┐
│         ESP32 DevKit            │
├─────────────────────────────────┤
│ GND ─────────┬──────── GND      │
│              │                  │
│ GPIO 26 ─→ STEP1              │
│ GPIO 27 ─→ DIR1               │
│            │                   │
│          ┌─┴─┐                 │
│          │   │ DRV8825 #1      │
│          │   │                 │
│         Motor 1 (Vertical)     │
│         (NEMA17)               │
│                                │
│ GPIO 32 ─→ STEP2              │
│ GPIO 33 ─→ DIR2               │
│            │                   │
│          ┌─┴─┐                 │
│          │   │ DRV8825 #2      │
│          │   │                 │
│         Motor 2 (Horizontal)   │
│         (NEMA17)               │
│                                │
│ GPIO 14 ─→ Servo MG90S        │
│ 5V ──────→ Servo (5V)         │
│ GND ──────→ Servo (GND)        │
└─────────────────────────────────┘
```

## 🖥️ Bước 2: Setup Phần Mềm

### 2.1 Cài Đặt Python & Dependencies

**Windows:**
```bash
# Cài Python 3.8+
# https://www.python.org/downloads/

# Clone/tải dự án
cd ParkingLot

# Tạo virtual environment
python -m venv venv
venv\Scripts\activate

# Cài dependencies
pip install -r requirements.txt

# YOLOv8 weights đã được train sẵn tại: ../train2/weights/best.pt
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# YOLOv8 weights đã được train sẵn tại: ../train2/weights/best.pt
```

### 2.2 Cài Đặt Arduino IDE (Cho ESP32)

1. Tải Arduino IDE: https://www.arduino.cc/en/software
2. Tools → Board Manager → Tìm "ESP32" → Cài
3. Tools → Manage Libraries → Cài:
   - AsyncTCP
   - ESPAsyncWebServer
   - AccelStepper
   - ESP32Servo

### 2.3 Upload Firmware ESP32

1. Mở `esp32/parking_lift.ino`
2. Tools → Board → "ESP32 Dev Module"
3. Tools → COM Port → Chọn port ESP32
4. Chỉnh sửa WiFi credentials:
   ```cpp
   const char *ssid = "YOUR_SSID";
   const char *password = "YOUR_PASSWORD";
   ```
5. Sketch → Upload
6. Mở Serial Monitor (115200 baud) → Xem IP ESP32

### 2.4 Chạy Python Server

**Windows:**
```bash
run.bat
```

**Linux/Mac:**
```bash
chmod +x run.sh
./run.sh
```

Server sẽ chạy tại `http://localhost:5000`

## ⚙️ Bước 3: Setup Hệ Thống

### 3.1 Cài Đặt Cơ Bản

1. Mở trình duyệt: `http://localhost:5000/admin/setup`
2. **Tab "Cài Đặt Chung"**
   - Tên bãi: "Bãi Đỗ Xe ABC"
   - Số tầng: 3
   - Slot/tầng: `0,5,5` (Tầng 1: 0, Tầng 2: 5, Tầng 3: 5)
   - Click "Lưu Cài Đặt"

### 3.2 Thiết Lập Camera

1. **Tab "Camera"**
   - Camera ID: `camera_0`
   - Tên: "Webcam Tầng 1"
   - Loại: "USB Webcam" (hoặc "IP Camera")
   - Nếu IP Camera, nhập Stream URL
   - Click "Thêm Camera"

### 3.3 Cấu Hình Lift

1. **Tab "Lift"**
   - Tầng: 2
   - IP Address: `192.168.1.100` (IP ESP32 dành cho tầng 2)
   - Port: 80
   - Click "Thêm Lift"
   - Lặp lại cho Tầng 3

### 3.4 Calibrate Tầng & Slot

**Quan Trọng: Phải calibrate để hệ thống biết di chuyển bao nhiêu bước**

1. **Tab "Tầng"**
2. Chọn Tầng: 2
3. **Tìm số bước để lên tầng 2:**
   - Mở page điều khiển ESP32: `http://<ESP32_IP>/`
   - Di chuyển motor 1 từng bước nhỏ bằng nút "Jog"
   - Đếm hoặc nhớ vị trí khi đạt đến tầng 2
   - Ví dụ: 2000 microsteps
   - Nhập: "2000"

4. **Tìm vị trí các slot:**
   - Tương tự, di chuyển motor 2 từng slot
   - Ghi lại vị trí: `{"1": 500, "2": 1000, "3": 1500, "4": 2000, "5": 2500}`
   - Nhập JSON đó
   - Click "Lưu Cấu Hình Tầng"

5. Lặp lại cho Tầng 3 (với số bước khác)

### 3.5 Kiểm Tra Servo

1. Mở page ESP32: `http://<ESP32_IP>/`
2. Thử các nút:
   - Thò Ra (180°): Servo đẩy pallet ra
   - Rút Vào (0°): Servo rút pallet vào
3. Nếu ngược lại, đảo các góc

## 🧪 Bước 4: Test Toàn Bộ Hệ Thống

### 4.1 Test Xe Vào

1. Trang chủ: `http://localhost:5000/`
2. Click "Xe Vào"
3. Chọn Camera
4. Nhập biển số: "30A12345"
5. Click "Xe Vào"
6. **Kỳ vọng:**
   - Hệ thống nhận diện (nếu có kích hoạt)
   - Lift tự động di chuyển đến tầng 2, slot 1
   - Servo thò ra để chứa xe
   - Xuất mã QR
   - Xe được ghi vào database

### 4.2 Test Lấy Xe

1. Click "Lấy Xe"
2. Nhập biển số vừa vào: "30A12345"
3. Click "Tìm Xe"
4. **Kỳ vọng:**
   - Trang hiển thị thông tin: Tầng 2, Slot 1
   - Hiển thị mã QR
   - Click "Lấy Xe Ngay"
   - Lift di chuyển đến tầng 2, slot 1
   - Servo thò ra
   - Sau 5 giây, servo rút vào
   - Xe được đánh dấu "left"

### 4.3 Test Dashboard

1. Vào Dashboard: `http://localhost:5000/dashboard`
2. Kiểm tra:
   - Thống kê: 1 xe đang đỗ, 9 slot trống
   - Tầng 2: 1/5
   - Danh sách xe có tên biển số vừa vào

## 🔧 Troubleshooting

### Vấn Đề 1: ESP32 không kết nối WiFi

**Triệu chứng:** Serial Monitor hiển thị "WiFi TIMEOUT"

**Giải pháp:**
```cpp
// Kiểm tra SSID/password
const char *ssid = "YOUR_SSID";
const char *password = "YOUR_PASSWORD";

// Nếu WiFi 5GHz, thử WiFi 2.4GHz
// Restart ESP32 (nút Reset)
```

### Vấn Đề 2: Motor không chuyển động

**Triệu chứng:** Di chuyển nhưng motor không quay

**Giải pháp:**
- Kiểm tra cắm DRV8825 đúng chân
- Kiểm tra power DRV8825 có 12V
- Kiểm tra motor có power
- Thử giảm speed/acceleration

### Vấn Đề 3: Servo gõ gõ nhưng không chuyển động

**Triệu chứng:** Servo phát âm thanh nhưng không quay

**Giải pháp:**
- Kiểm tra servo có 5V riêng (không chia từ ESP32)
- Kiểm tra GND chung giữa ESP32 và servo
- Thử góc khác (0, 45, 90, 180)
- Thử servo khác

### Vấn Đề 4: YOLOv8 chậm/không nhận diện

**Giải pháp:**
- Kiểm tra weights file có tồn tại
- Thử ảnh khác nhau để test
- Giảm image resolution
- Kiểm tra GPU (nếu có CUDA)

### Vấn Đề 5: Camera không hiển thị

**Giải pháp:**
- Kiểm tra webcam kết nối đúng
- Thử chỉ số camera khác (0, 1, 2...)
- Test camera với ứng dụng khác (VLC, etc.)
- Cho phép Flask access camera (firewall)

## 📊 Kiểm Tra Log

### Flask Logs
```bash
# Xem console khi chạy run.bat/run.sh
# Hoặc xem tệp: parking_system.log
```

### ESP32 Serial Monitor
```
Tools → Serial Monitor
Baudrate: 115200
Xem logs thời gian thực
```

## 🎓 Tip & Tricks

1. **Calibrate lại:** Xóa `parking.db` để reset toàn bộ
2. **Test camera:** Thêm URL streaming để xem trực tiếp
3. **Debug motor:** Dùng app ESP32 web để test từng motor
4. **Performance:** Chạy detection mỗi 2-3 giây thay vì mỗi frame

## ✅ Checklist Cuối Cùng

- [ ] Phần cứng lắp ráp xong
- [ ] ESP32 upload firmware thành công
- [ ] Python dependencies cài xong
- [ ] Flask server chạy (port 5000)
- [ ] WiFi ESP32 kết nối
- [ ] Cấu hình bãi hoàn chỉnh
- [ ] Camera detect được
- [ ] Motor 1 chuyển động
- [ ] Motor 2 chuyển động
- [ ] Servo quay được
- [ ] Test xe vào thành công
- [ ] Test lấy xe thành công
- [ ] Dashboard hiển thị đúng

---

**Lưu Ý Quan Trọng:**
- YOLOv8 weights đã được train sẵn tại: `../train2/weights/best.pt`
- Không cần download thêm, hệ thống sẽ tự động tìm đường dẫn đó
- Nếu gặp vấn đề, kiểm tra Serial Monitor và Flask logs!

