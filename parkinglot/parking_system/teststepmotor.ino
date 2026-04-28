#include <WiFi.h>
#include <AsyncTCP.h>
#include <ESPAsyncWebServer.h>
#include <AccelStepper.h>
#include <ESP32Servo.h>

// ===== WiFi STA (connect to router) =====
const char *ssid = "qquochoang";
const char *password = "quochoang";

AsyncWebServer server(80);

// ===== DRV8825 STEP/DIR =====
#define motorInterfaceType AccelStepper::DRIVER

const int STEP1 = 26;
const int DIR1  = 27;
const int STEP2 = 32;
const int DIR2  = 33;

// Enable pin (set -1 if unused)
const int EN_PIN = -1;

AccelStepper stepper1(motorInterfaceType, STEP1, DIR1);
AccelStepper stepper2(motorInterfaceType, STEP2, DIR2);

// ===== Servo MG90S =====
const int SERVO_PIN = 14;
Servo servo;
volatile int servoAngle = 180;

// ===== Microstep info (NEMA17 1.8deg, 1/32 microstep) =====
const long FULL_STEPS_PER_REV = 200;
const long MICROSTEP = 32;
const long STEPS_PER_REV = FULL_STEPS_PER_REV * MICROSTEP; // 6400

// ===== Params =====
volatile long jogStep = 200;   // microsteps per jog
volatile float spd1 = 2000, acc1 = 1500;
volatile float spd2 = 1800, acc2 = 1200;

static inline AccelStepper& getStepper(int m) {
  return (m == 1) ? stepper1 : stepper2;
}

void applyParams() {
  stepper1.setMaxSpeed(spd1);
  stepper1.setAcceleration(acc1);
  stepper2.setMaxSpeed(spd2);
  stepper2.setAcceleration(acc2);
}

const char INDEX_HTML[] PROGMEM = R"rawliteral(
<!doctype html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>ESP32 Motor Control</title>
  <style>
    body{font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,"Noto Sans",sans-serif;margin:16px;max-width:900px}
    .card{border:1px solid #ddd;border-radius:12px;padding:14px;margin:12px 0}
    button{padding:10px 14px;margin:4px;border-radius:10px;border:1px solid #ccc;background:#fafafa}
    input[type="number"],input[type="range"]{width:100%}
    .row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
    .small{font-size:12px;color:#666}
    .mono{font-family:ui-monospace,Menlo,Consolas,monospace}
  </style>
</head>
<body>
  <h2>ESP32 Web Control: 2 Stepper + Servo</h2>
  <div class="small">Truy cap dia chi IP cua ESP32 (xem Serial Monitor). Vi du: <span class="mono">http://192.168.1.xx</span></div>

  <div class="card">
    <h3>Stepper Settings</h3>
    <label>Jog step (microsteps)</label>
    <input id="jog" type="number" value="200" min="1" step="1">
    <button onclick="setJog()">Set Jog</button>

    <div class="row">
      <div>
        <h4>Motor 1</h4>
        <label>Speed (steps/s)</label>
        <input id="s1" type="number" value="2000" min="1" step="50">
        <label>Accel (steps/s^2)</label>
        <input id="a1" type="number" value="1500" min="1" step="50">
        <button onclick="setSA(1)">Apply</button>

        <div>
          <button onclick="jog(1,-1)">Left</button>
          <button onclick="stopM(1)">Stop</button>
          <button onclick="jog(1, 1)">Right</button>
        </div>

        <label>Go to position (microsteps)</label>
        <input id="p1" type="number" value="0" step="100">
        <button onclick="gotoPos(1)">Go</button>
        <button onclick="home(1)">Home (0)</button>
      </div>

      <div>
        <h4>Motor 2</h4>
        <label>Speed (steps/s)</label>
        <input id="s2" type="number" value="1800" min="1" step="50">
        <label>Accel (steps/s^2)</label>
        <input id="a2" type="number" value="1200" min="1" step="50">
        <button onclick="setSA(2)">Apply</button>

        <div>
          <button onclick="jog(2,-1)">Left</button>
          <button onclick="stopM(2)">Stop</button>
          <button onclick="jog(2, 1)">Right</button>
        </div>

        <label>Go to position (microsteps)</label>
        <input id="p2" type="number" value="0" step="100">
        <button onclick="gotoPos(2)">Go</button>
        <button onclick="home(2)">Home (0)</button>
      </div>
    </div>

    <div class="small">Neu mat buoc/nhay: giam speed/accel. Microstep 1/32 -> so buoc lon.</div>
  </div>

  <div class="card">
    <h3>Servo MG90S</h3>
    <label>Angle: <span id="angTxt">90</span> deg</label>
    <input id="ang" type="range" min="0" max="180" value="90" oninput="angTxt.innerText=this.value">
    <button onclick="setServo()">Set Angle</button>
    <div>
      <button onclick="preset(20)">Close (20)</button>
      <button onclick="preset(160)">Open (160)</button>
      <button onclick="preset(90)">Middle (90)</button>
    </div>
  </div>

  <div class="card">
    <h3>Status</h3>
    <button onclick="refresh()">Refresh</button>
    <pre id="st" class="mono"></pre>
  </div>

<script>
async function api(url){
  const r = await fetch(url);
  return await r.text();
}
function setJog(){
  const v = document.getElementById('jog').value;
  api(`/setJog?v=${encodeURIComponent(v)}`).then(refresh);
}
function setSA(m){
  const s = document.getElementById(m===1?'s1':'s2').value;
  const a = document.getElementById(m===1?'a1':'a2').value;
  api(`/setSA?m=${m}&s=${encodeURIComponent(s)}&a=${encodeURIComponent(a)}`).then(refresh);
}
function jog(m,dir){
  api(`/jog?m=${m}&dir=${dir}`).then(refresh);
}
function stopM(m){
  api(`/stop?m=${m}`).then(refresh);
}
function gotoPos(m){
  const p = document.getElementById(m===1?'p1':'p2').value;
  api(`/goto?m=${m}&p=${encodeURIComponent(p)}`).then(refresh);
}
function home(m){
  api(`/home?m=${m}`).then(refresh);
}
function setServo(){
  const a = document.getElementById('ang').value;
  api(`/servo?a=${encodeURIComponent(a)}`).then(refresh);
}
function preset(a){
  document.getElementById('ang').value = a;
  document.getElementById('angTxt').innerText = a;
  api(`/servo?a=${a}`).then(refresh);
}
function refresh(){
  api('/status').then(t => { document.getElementById('st').textContent = t; });
}
refresh();
</script>
</body>
</html>
)rawliteral";

void handleSerial();

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(10);
  delay(500);

  if (EN_PIN != -1) {
    pinMode(EN_PIN, OUTPUT);
    digitalWrite(EN_PIN, LOW); // enable (DRV8825)
  }

  applyParams();
  stepper1.setCurrentPosition(0);
  stepper2.setCurrentPosition(0);

  // Servo init
  servo.setPeriodHertz(50);
  servo.attach(SERVO_PIN, 500, 2400);
  servo.write(servoAngle);

  // WiFi connect
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  Serial.print("Connecting to WiFi");
  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print(".");
    if (millis() - t0 > 20000) {
      Serial.println("\nWiFi connect TIMEOUT.");
      break;
    }
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nConnected!");
    Serial.print("IP: http://");
    Serial.println(WiFi.localIP());
  }

  // Routes
  server.on("/", HTTP_GET, [](AsyncWebServerRequest *request){
    request->send_P(200, "text/html", INDEX_HTML);
  });

  server.on("/setJog", HTTP_GET, [](AsyncWebServerRequest *request){
    if (request->hasParam("v")) jogStep = request->getParam("v")->value().toInt();
    request->send(200, "text/plain", "OK");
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

  server.on("/jog", HTTP_GET, [](AsyncWebServerRequest *request){
    int m = request->hasParam("m") ? request->getParam("m")->value().toInt() : 1;
    int dir = request->hasParam("dir") ? request->getParam("dir")->value().toInt() : 1;

    AccelStepper& st = getStepper(m);
    long target = st.currentPosition() + (long)dir * jogStep;
    st.moveTo(target);

    request->send(200, "text/plain", "OK");
  });

  server.on("/goto", HTTP_GET, [](AsyncWebServerRequest *request){
    int m = request->hasParam("m") ? request->getParam("m")->value().toInt() : 1;
    long p = request->hasParam("p") ? request->getParam("p")->value().toInt() : 0;

    getStepper(m).moveTo(p);
    request->send(200, "text/plain", "OK");
  });

  server.on("/home", HTTP_GET, [](AsyncWebServerRequest *request){
    int m = request->hasParam("m") ? request->getParam("m")->value().toInt() : 1;
    getStepper(m).moveTo(0);
    request->send(200, "text/plain", "OK");
  });

  server.on("/stop", HTTP_GET, [](AsyncWebServerRequest *request){
    int m = request->hasParam("m") ? request->getParam("m")->value().toInt() : 1;
    AccelStepper& st = getStepper(m);
    st.stop();
    request->send(200, "text/plain", "OK");
  });

  server.on("/servo", HTTP_GET, [](AsyncWebServerRequest *request){
    if (request->hasParam("a")) {
      int a = request->getParam("a")->value().toInt();
      if (a < 0) a = 0;
      if (a > 180) a = 180;
      servoAngle = a;
      servo.write(servoAngle);
    }
    request->send(200, "text/plain", "OK");
  });

  server.on("/status", HTTP_GET, [](AsyncWebServerRequest *request){
    String s;
    s += "Motor1 pos=" + String(stepper1.currentPosition()) + " toGo=" + String(stepper1.distanceToGo()) + "\n";
    s += "Motor2 pos=" + String(stepper2.currentPosition()) + " toGo=" + String(stepper2.distanceToGo()) + "\n";
    s += "jogStep=" + String(jogStep) + "\n";
    s += "spd1=" + String(spd1) + " acc1=" + String(acc1) + "\n";
    s += "spd2=" + String(spd2) + " acc2=" + String(acc2) + "\n";
    s += "servoAngle=" + String(servoAngle) + "\n";
    s += "stepsPerRev=" + String(STEPS_PER_REV) + "\n";
    request->send(200, "text/plain", s);
  });

  server.begin();
  Serial.println("Web server started.");
}

void loop() {
  stepper1.run();
  stepper2.run();
  handleSerial();
}

void handleSerial() {
  while (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.length() == 0) continue;

    long lv1, lv2;
    int iv1;

    if (line.startsWith("SETJOG")) {
      if (sscanf(line.c_str(), "SETJOG %ld", &lv1) == 1 && lv1 > 0) {
        jogStep = lv1;
        Serial.println("OK");
      } else {
        Serial.println("ERR");
      }
    } else if (line.startsWith("SETSA")) {
      if (sscanf(line.c_str(), "SETSA %d %ld %ld", &iv1, &lv1, &lv2) == 3) {
        if (iv1 == 1) { spd1 = lv1; acc1 = lv2; }
        else          { spd2 = lv1; acc2 = lv2; }
        applyParams();
        Serial.println("OK");
      } else {
        Serial.println("ERR");
      }
    } else if (line.startsWith("JOG")) {
      if (sscanf(line.c_str(), "JOG %d %ld", &iv1, &lv1) == 2) {
        AccelStepper& st = getStepper(iv1);
        long target = st.currentPosition() + (long)lv1 * jogStep;
        st.moveTo(target);
        Serial.println("OK");
      } else {
        Serial.println("ERR");
      }
    } else if (line.startsWith("GOTO")) {
      if (sscanf(line.c_str(), "GOTO %d %ld", &iv1, &lv1) == 2) {
        getStepper(iv1).moveTo(lv1);
        Serial.println("OK");
      } else {
        Serial.println("ERR");
      }
    } else if (line.startsWith("HOME")) {
      if (sscanf(line.c_str(), "HOME %d", &iv1) == 1) {
        getStepper(iv1).moveTo(0);
        Serial.println("OK");
      } else {
        Serial.println("ERR");
      }
    } else if (line.startsWith("STOP")) {
      if (sscanf(line.c_str(), "STOP %d", &iv1) == 1) {
        getStepper(iv1).stop();
        Serial.println("OK");
      } else {
        Serial.println("ERR");
      }
    } else if (line.startsWith("SERVO")) {
      if (sscanf(line.c_str(), "SERVO %ld", &lv1) == 1) {
        if (lv1 < 0) lv1 = 0;
        if (lv1 > 180) lv1 = 180;
        servoAngle = lv1;
        servo.write(servoAngle);
        Serial.println("OK");
      } else {
        Serial.println("ERR");
      }
    } else if (line.startsWith("STATUS")) {
      String s;
      s += "Motor1 pos=" + String(stepper1.currentPosition()) + " toGo=" + String(stepper1.distanceToGo()) + "\n";
      s += "Motor2 pos=" + String(stepper2.currentPosition()) + " toGo=" + String(stepper2.distanceToGo()) + "\n";
      s += "jogStep=" + String(jogStep) + "\n";
      s += "spd1=" + String(spd1) + " acc1=" + String(acc1) + "\n";
      s += "spd2=" + String(spd2) + " acc2=" + String(acc2) + "\n";
      s += "servoAngle=" + String(servoAngle) + "\n";
      s += "stepsPerRev=" + String(STEPS_PER_REV);
      Serial.println(s);
    } else {
      Serial.println("UNKNOWN");
    }
  }
}
