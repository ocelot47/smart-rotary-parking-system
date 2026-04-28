# 📡 Hướng Dẫn Cấu Hình ESP32

## 1️⃣ Chuẩn Bị Hardware

### Linh Kiện Cần Thiết
```
□ ESP32 Dev Kit x2 (một cho mỗi tầng)
□ NEMA17 Stepper Motor x2 (mỗi ESP32)
□ DRV8825 Stepper Driver x2 (mỗi ESP32)
□ MG90S Servo x1 (mỗi ESP32)
□ Dây DuPont (20-30 sợi)
□ Breadboard (hoặc mạch welded)
□ Power supply 5V/2A (cho stepper)
□ Power supply 5V/1A (cho servo)
□ USB Cable (lập trình ESP32)
```

### Sơ Đồ Kết Nối

```
ESP32 Pin               Component
════════════════════════════════════════════
GND                  ← GND (mạch điều khiển)
5V                   ← VCC (stepper, servo)

GPIO 26 (STEP1)      → DRV8825 STEP (Motor 1)
GPIO 27 (DIR1)       → DRV8825 DIR  (Motor 1)

GPIO 32 (STEP2)      → DRV8825 STEP (Motor 2)
GPIO 33 (DIR2)       → DRV8825 DIR  (Motor 2)

GPIO 14 (PWM)        → Servo Signal (MG90S)

GND                  → DRV8825 GND
5V                   → DRV8825 VDD

GND                  → Stepper Motor GND
Power                → Stepper Motor Power

GND                  → Servo GND
5V                   → Servo VCC
Signal               → GPIO 14
```

### DRV8825 Cấu Hình
```
Chân Enable: GND (luôn bật)
Chân MS0, MS1, MS2: GND (full step mode)
              hoặc HIGH (1/32 microstep)
```

## 2️⃣ Chuẩn Bị Phần Mềm

### Cài Đặt Arduino IDE
1. Tải: https://www.arduino.cc/en/software
2. Cài đặt xong, mở Arduino IDE
3. **Preferences** → Cộng thêm board manager URL:
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```

### Cài ESP32 Board
1. **Tools** → **Board Manager**
2. Tìm "esp32" → Cài **ESP32 by Espressif Systems**

### Cài Thư Viện
**Sketch** → **Include Library** → **Manage Libraries**

Tìm và cài:
- [ ] `AccelStepper` by Mike McCauley
- [ ] `ESP32Servo` by Kevin Harrington
- [ ] `AsyncTCP` by me-no-dev
- [ ] `ESPAsyncWebServer` by me-no-dev

## 3️⃣ Cấu Hình WiFi

### Edit file: `esp32/parking_lift.ino`

```cpp
// Dòng 21-22: Thay WiFi của bạn
const char *ssid = "YOUR_WIFI_NAME";        // ← THAY ĐÂY
const char *password = "YOUR_WIFI_PASSWORD"; // ← THAY ĐÂY
```

Hoặc dùng **Secure WiFi** nếu cần:
```cpp
// Thêm vào setup():
WiFi.mode(WIFI_STA);
WiFi.begin(ssid, password);
```

## 4️⃣ Upload Firmware

### Bước 1: Kết Nối ESP32
```
USB Cable → Computer → ESP32
```

### Bước 2: Chọn Board
**Tools** → **Board** → **ESP32 Dev Module**

### Bước 3: Chọn Port
**Tools** → **Port** → **COM3** (hoặc port của bạn)

### Bước 4: Upload
**Sketch** → **Upload** 
hoặc nhấn **Ctrl+U**

Chờ cho đến khi xong:
```
Connecting........_____....._____._____
Leaving... Hard resetting via RTS pin...
```

## 5️⃣ Kiểm Tra Kết Nối

### Mở Serial Monitor
**Tools** → **Serial Monitor**
```
Baud Rate: 115200
```

Sẽ thấy:
```
Connecting to WiFi: your_wifi_name
....
WiFi connected!
IP address: 192.168.1.100
HTTP server started on port 80
```

### Test API
Mở browser:
```
http://192.168.1.100/test
```
Sẽ hiện: `ESP32 Parking Lift Controller - OK`

## 6️⃣ Calibration (Cần Thiết)

### Calibrate Vertical Motor (Motor 1)

1. **Home Position**
   ```
   http://192.168.1.100/home
   ```
   Motor đi về vị trí zero

2. **Đi đến Floor 2**
   - Đạo động motor thủ công đến vị trí floor 2
   - Kiểm tra bao nhiêu steps cần
   - Update trong `parking_lift.ino`:
   ```cpp
   floors[2].steps_to_floor = 10000;  // ← Thay số steps
   ```

3. **Đi đến Floor 3**
   - Tương tự với floor 3
   ```cpp
   floors[3].steps_to_floor = 20000;  // ← Thay số steps
   ```

### Calibrate Horizontal Motor (Motor 2)

Tương tự, đo khoảng cách X cho mỗi slot:
```cpp
Floor floors[3] = {
  {1, 0, 0, {0, 0, 0, 0, 0}},
  {2, 10000, 5, {0, 2000, 4000, 6000, 8000}},  // ← Thay X
  {3, 20000, 5, {0, 2000, 4000, 6000, 8000}}
};
```

## 7️⃣ Test Endpoints

### Test Vertical Movement
```bash
# Move to floor 2
curl "http://192.168.1.100/moveToFloor?floor=2"

# Move to floor 2, slot 3
curl "http://192.168.1.100/moveToFloor?floor=2&slot=3"
```

### Test Servo
```bash
# Deploy pallet (180°)
curl "http://192.168.1.100/servo?angle=180"

# Retract pallet (0°)
curl "http://192.168.1.100/servo?angle=0"
```

### Test Speed
```bash
# Set speed 5000 microseconds
curl "http://192.168.1.100/setSA?speed=5000"
```

### Get Status
```bash
curl "http://192.168.1.100/status"
```
Response:
```json
{"floor":2,"x":4000,"y":10000,"motor1_speed":5000,"motor2_speed":5000}
```

## 8️⃣ Gán IP Tĩnh (Optional nhưng Nên Làm)

### Trong Arduino IDE
Edit `parking_lift.ino`:
```cpp
// Thêm sau WiFi.begin():
IPAddress local_ip(192, 168, 1, 100);
IPAddress gateway(192, 168, 1, 1);
IPAddress subnet(255, 255, 255, 0);

WiFi.config(local_ip, gateway, subnet);
WiFi.begin(ssid, password);
```

Hoặc dùng DHCP static binding trong Router.

### Gán IP Cho 2 ESP32
```
ESP32 #1: 192.168.1.100 (Tầng 2)
ESP32 #2: 192.168.1.101 (Tầng 3)
```

Update trong GUI cài đặt hoặc `config.py`:
```python
ESP32_LIFT_IP_2 = "192.168.1.100"
ESP32_LIFT_IP_3 = "192.168.1.101"
```

## 9️⃣ Troubleshooting

### ❌ "Failed to connect to WiFi"
```
✓ Kiểm tra SSID & password đúng không
✓ ESP32 gần router WiFi
✓ Router cho phép kết nối thiết bị mới
```

### ❌ "COM port not found"
```
✓ Cài driver CP210x: https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers
✓ Kiểm tra USB cable (không phải charging-only cable)
✓ Restart Arduino IDE
```

### ❌ "Upload timeout"
```
✓ Nhấn nút BOOT trên ESP32 trong lúc upload
✓ Thay USB port (thử port khác)
✓ Restart ESP32: nhấn nút RST
```

### ❌ "Motor không chuyển động"
```
✓ Kiểm tra pin STEP/DIR kết nối đúng
✓ Kiểm tra power supply cho motor
✓ Test DRV8825 LED (có sáng không)
✓ Đảo DIR pin xem motor quay ngược
```

### ❌ "Servo không hoạt động"
```
✓ Kiểm tra pin GPIO 14 kết nối servo signal
✓ Kiểm tra power servo 5V (khoảng 1A)
✓ Test servo riêng với code blinky
```

## 🔟 Deploy 2 ESP32

### Lần 1: Tầng 2
```cpp
const char *ssid = "your_wifi";
// IP: 192.168.1.100
```
Upload & test thành công.

### Lần 2: Tầng 3
1. Tạo bản copy file `parking_lift.ino`
2. Chỉnh sửa IP:
```cpp
IPAddress local_ip(192, 168, 1, 101);  // ← Thay 101
```
3. Upload ESP32 thứ 2

### Kiểm Tra
```bash
ping 192.168.1.100  # Tầng 2
ping 192.168.1.101  # Tầng 3

curl http://192.168.1.100/status
curl http://192.168.1.101/status
```

## 📚 Tham Khảo Thêm

- AccelStepper: http://www.airspayce.com/mikem/arduino/AccelStepper/
- ESP32: https://docs.espressif.com/projects/esp-idf/
- DRV8825: https://www.pololu.com/product/2133

---

**Status**: ✅ Sẵn Sàng  
**Phiên Bản**: 1.0
