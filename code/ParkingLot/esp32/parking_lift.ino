/*
  BÃI ĐỖ XE THÔNG MINH - ESP32 FIRMWARE
  
  Quản lý hệ thống lift tầng tròn với:
  - 2 stepper motors (1 = vertical, 2 = horizontal)
  - 1 servo MG90S (điều khiển pallet)
  - Web server để giao tiếp với Python server
  
  Mạch điều khiển: 
  - Motor 1 (nâng): STEP=26, DIR=27
  - Motor 2 (di chuyển): STEP=32, DIR=33
  - Servo: GPIO 14
*/

#include <WiFi.h>
#include <AsyncTCP.h>
#include <ESPAsyncWebServer.h>
#include <AccelStepper.h>
#include <ESP32Servo.h>
#include <EEPROM.h>

// ===== WIFI CONFIG =====
const char *ssid = "qquochoang";
const char *password = "quochoang";

AsyncWebServer server(80);

// ===== STEPPER MOTORS =====
#define motorInterfaceType AccelStepper::DRIVER

const int STEP1 = 26;  // Motor 1 - vertical (lên tầng)
const int DIR1  = 27;

const int STEP2 = 32;  // Motor 2 - horizontal (di chuyển slot)
const int DIR2  = 33;

const int EN_PIN = -1; // Không dùng enable pin

AccelStepper stepper1(motorInterfaceType, STEP1, DIR1);
AccelStepper stepper2(motorInterfaceType, STEP2, DIR2);

// ===== SERVO =====
const int SERVO_PIN = 14;
Servo servo;
volatile int servoAngle = 90;

// ===== MICROSTEP CONFIG =====
const long FULL_STEPS_PER_REV = 200;
const long MICROSTEP = 32;
const long STEPS_PER_REV = FULL_STEPS_PER_REV * MICROSTEP; // 6400

// ===== PARAMETERS =====
volatile long jogStep = 200;
volatile float spd1 = 2000, acc1 = 1500;
volatile float spd2 = 1800, acc2 = 1200;

// Floor and slot configuration
struct FloorConfig {
  int stepsToFloor;
  int slotPositions[5]; // Max 5 slots per floor
};

FloorConfig floors[4]; // Index 0 unused, 1-3 for floors

// ===== STATUS VARIABLES =====
struct SystemStatus {
  bool isMoving = false;
  int currentFloor = 1;
  int currentSlot = 0;
  bool servoDeployed = false;
  long lastHeartbeat = 0;
  char lastCommand[128] = "";
} sysStatus;

// ===== HELPER FUNCTIONS =====

static inline AccelStepper& getStepper(int m) {
  return (m == 1) ? stepper1 : stepper2;
}

void applyParams() {
  stepper1.setMaxSpeed(spd1);
  stepper1.setAcceleration(acc1);
  stepper2.setMaxSpeed(spd2);
  stepper2.setAcceleration(acc2);
}

void initializeFloorConfig() {
  // Default floor configuration
  // Tầng 1: entrance (không lưu xe)
  floors[1].stepsToFloor = 0;
  
  // Tầng 2: 5 slots
  floors[2].stepsToFloor = 2000;
  for (int i = 0; i < 5; i++) {
    floors[2].slotPositions[i] = (i + 1) * 500; // Slot 1-5
  }
  
  // Tầng 3: 5 slots
  floors[3].stepsToFloor = 4000;
  for (int i = 0; i < 5; i++) {
    floors[3].slotPositions[i] = (i + 1) * 500;
  }
}

void saveFloorConfig(int floor) {
  // EEPROM save (optional)
  // For now, just in memory
}

// ===== HTML INTERFACE =====

const char INDEX_HTML[] PROGMEM = R"rawliteral(
<!doctype html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Lift Control - Parking</title>
  <style>
    body{font-family:system-ui,sans-serif;margin:16px;max-width:900px;background:#f5f7fa}
    .card{background:white;border:1px solid #ddd;border-radius:12px;padding:20px;margin:12px 0;box-shadow:0 2px 8px rgba(0,0,0,0.1)}
    button{padding:10px 14px;margin:4px;border-radius:8px;border:1px solid #ccc;background:#fafafa;cursor:pointer}
    button:hover{background:#efefef}
    input[type="number"],select{width:100%;padding:10px;border:1px solid #ddd;border-radius:8px;margin:5px 0}
    .row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
    .small{font-size:12px;color:#666}
    .mono{font-family:monospace}
    .status{background:#f0f0f0;padding:10px;border-radius:8px;margin:10px 0}
    .success{color:#28a745}
    .error{color:#dc3545}
    h3{color:#333;border-bottom:2px solid #667eea;padding-bottom:10px}
  </style>
</head>
<body>
  <h2>🚗 Hệ Thống Nâng Hạ Xe - Lift Control</h2>
  
  <div class="card">
    <h3>Trạng Thái Hệ Thống</h3>
    <pre id="st" class="mono" style="background:#f5f5f5;padding:10px;border-radius:8px"></pre>
    <button onclick="refresh()">Làm Tươi</button>
  </div>

  <div class="card">
    <h3>Cài Đặt Stepper</h3>
    <div class="row">
      <div>
        <h4>Motor 1 (Nâng Hạ)</h4>
        <label>Tốc Độ (µsteps/s)</label>
        <input id="s1" type="number" value="2000" min="1" step="50">
        <label>Gia Tốc (µsteps/s²)</label>
        <input id="a1" type="number" value="1500" min="1" step="50">
        <button onclick="setSA(1)">Áp Dụng</button>
      </div>
      <div>
        <h4>Motor 2 (Di Chuyển)</h4>
        <label>Tốc Độ (µsteps/s)</label>
        <input id="s2" type="number" value="1800" min="1" step="50">
        <label>Gia Tốc (µsteps/s²)</label>
        <input id="a2" type="number" value="1200" min="1" step="50">
        <button onclick="setSA(2)">Áp Dụng</button>
      </div>
    </div>
  </div>

  <div class="card">
    <h3>Điều Khiển Di Chuyển</h3>
    <label>Chọn Tầng:</label>
    <select id="floorSelect">
      <option value="1">Tầng 1 (Entrance)</option>
      <option value="2">Tầng 2</option>
      <option value="3">Tầng 3</option>
    </select>
    
    <label>Chọn Slot (1-5):</label>
    <input id="slotSelect" type="number" min="1" max="5" value="1">
    
    <button onclick="moveToFloorSlot()" style="width:100%;padding:12px;background:#667eea;color:white;border:none;border-radius:8px;font-weight:bold">
      Di Chuyển Đến Tầng & Slot
    </button>
  </div>

  <div class="card">
    <h3>Điều Khiển Servo (Pallet)</h3>
    <div class="row">
      <button onclick="deployPallet()" style="background:#28a745;color:white;width:100%">
        🚀 Thò Ra (180°)
      </button>
      <button onclick="retractPallet()" style="background:#ff6b6b;color:white;width:100%">
        🔄 Rút Vào (0°)
      </button>
    </div>
  </div>

  <div class="card">
    <h3>Thao Tác Nâng/Hạ</h3>
    <label>Góc Servo:</label>
    <input id="ang" type="range" min="0" max="180" value="90" oninput="document.getElementById('angTxt').innerText=this.value">
    <p>Góc hiện tại: <span id="angTxt">90</span>°</p>
    <button onclick="setServo()" style="width:100%;padding:10px;background:#667eea;color:white;border:none">Đặt Góc</button>
  </div>

<script>
async function api(url){
  const r = await fetch(url);
  return await r.text();
}
function setSA(m){
  const s = document.getElementById(m===1?'s1':'s2').value;
  const a = document.getElementById(m===1?'a1':'a2').value;
  api(`/setSA?m=${m}&s=${s}&a=${a}`).then(refresh);
}
function setServo(){
  const a = document.getElementById('ang').value;
  api(`/servo?a=${a}`).then(refresh);
}
function deployPallet(){
  api('/servo?a=180').then(refresh);
}
function retractPallet(){
  api('/servo?a=0').then(refresh);
}
function moveToFloorSlot(){
  const floor = document.getElementById('floorSelect').value;
  const slot = document.getElementById('slotSelect').value;
  api(`/moveToFloor?floor=${floor}&slot=${slot}`).then(refresh);
}
function refresh(){
  api('/status').then(t => { document.getElementById('st').textContent = t; });
}
refresh();
setInterval(refresh, 2000);
</script>
</body>
</html>
)rawliteral";

// ===== SETUP =====

void setup() {
  Serial.begin(115200);
  delay(500);
  
  Serial.println("\n\n===== PARKING LOT LIFT SYSTEM =====");

  if (EN_PIN != -1) {
    pinMode(EN_PIN, OUTPUT);
    digitalWrite(EN_PIN, LOW);
  }

  // Initialize stepper
  applyParams();
  stepper1.setCurrentPosition(0);
  stepper2.setCurrentPosition(0);

  // Initialize servo
  servo.setPeriodHertz(50);
  servo.attach(SERVO_PIN, 500, 2400);
  servo.write(servoAngle);

  // Initialize floor config
  initializeFloorConfig();

  // WiFi
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  Serial.print("Connecting to WiFi");
  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print(".");
    if (millis() - t0 > 20000) {
      Serial.println("\nWiFi TIMEOUT");
      break;
    }
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nConnected!");
    Serial.print("IP: http://");
    Serial.println(WiFi.localIP());
  }

  // Web server routes
  server.on("/", HTTP_GET, [](AsyncWebServerRequest *request){
    request->send_P(200, "text/html", INDEX_HTML);
  });

  server.on("/setSA", HTTP_GET, [](AsyncWebServerRequest *request){
    int m = request->hasParam("m") ? request->getParam("m")->value().toInt() : 1;
    float s = request->hasParam("s") ? request->getParam("s")->value().toFloat() : 1000;
    float a = request->hasParam("a") ? request->getParam("a")->value().toFloat() : 500;

    if (m == 1) { spd1 = s; acc1 = a; }
    else        { spd2 = s; acc2 = a; }

    applyParams();
    request->send(200, "text/plain", "OK");
  });

  server.on("/servo", HTTP_GET, [](AsyncWebServerRequest *request){
    if (request->hasParam("a")) {
      int a = request->getParam("a")->value().toInt();
      if (a < 0) a = 0;
      if (a > 180) a = 180;
      servoAngle = a;
      servo.write(servoAngle);
      sysStatus.servoDeployed = (a > 90);
    }
    request->send(200, "text/plain", "OK");
  });

  server.on("/moveToFloor", HTTP_GET, [](AsyncWebServerRequest *request){
    int floor = request->hasParam("floor") ? request->getParam("floor")->value().toInt() : 1;
    int slot = request->hasParam("slot") ? request->getParam("slot")->value().toInt() : 1;
    
    if (floor < 1 || floor > 3 || slot < 1 || slot > 5) {
      request->send(400, "text/plain", "Invalid floor or slot");
      return;
    }

    // Move to floor
    long verticalPos = floors[floor].stepsToFloor;
    stepper1.moveTo(verticalPos);

    // Move to slot
    if (floor > 1) {
      long horizontalPos = floors[floor].slotPositions[slot - 1];
      stepper2.moveTo(horizontalPos);
    }

    sysStatus.currentFloor = floor;
    sysStatus.currentSlot = slot;
    sysStatus.isMoving = true;

    request->send(200, "text/plain", "Moving to floor " + String(floor) + " slot " + String(slot));
  });

  server.on("/status", HTTP_GET, [](AsyncWebServerRequest *request){
    String s;
    s += "=== LIFT STATUS ===\n";
    s += "Motor1(Vertical) pos=" + String(stepper1.currentPosition()) + " toGo=" + String(stepper1.distanceToGo()) + "\n";
    s += "Motor2(Horizontal) pos=" + String(stepper2.currentPosition()) + " toGo=" + String(stepper2.distanceToGo()) + "\n";
    s += "Current Floor=" + String(sysStatus.currentFloor) + " Slot=" + String(sysStatus.currentSlot) + "\n";
    s += "Servo Angle=" + String(servoAngle) + " Deployed=" + String(sysStatus.servoDeployed) + "\n";
    s += "IsMoving=" + String(sysStatus.isMoving) + "\n";
    s += "Speed1=" + String(spd1) + " Acc1=" + String(acc1) + "\n";
    s += "Speed2=" + String(spd2) + " Acc2=" + String(acc2) + "\n";
    request->send(200, "text/plain", s);
  });

  server.onNotFound([](AsyncWebServerRequest *request){
    request->send(404, "text/plain", "Not found");
  });

  server.begin();
  Serial.println("Web server started");
}

// ===== LOOP =====

void loop() {
  // Run stepper motors
  stepper1.run();
  stepper2.run();

  // Check if movement is complete
  if (sysStatus.isMoving && stepper1.distanceToGo() == 0 && stepper2.distanceToGo() == 0) {
    sysStatus.isMoving = false;
    Serial.println("Movement complete");
  }

  delay(10);
}
