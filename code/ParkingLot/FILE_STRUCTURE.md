📦 DANH SÁCH TẤT CẢ CÁC TỆP & THƯ MỤC

================================================================================
🎯 START HERE (Bắt Đầu Từ Đây)
================================================================================

📄 START_HERE.md                ← 👈 BẮT ĐẦU BẰNG FILE NÀY
   - Welcome message
   - Quick overview
   - 3 bước chạy nhanh

📄 QUICK_START.md               ← Quick setup (5 phút)
   - install.bat
   - run_gui.bat
   - Common commands
   - Troubleshooting

================================================================================
📚 DOCUMENTATION (Tài Liệu)
================================================================================

📄 README.md                    ← Original full guide
📄 OVERVIEW.md                  ← System summary
📄 README_GUI.md                ← GUI detailed guide
📄 ARCHITECTURE.md              ← System design & architecture
📄 ESP32_SETUP.md               ← Hardware configuration

================================================================================
🚀 SCRIPTS (Chạy Hệ Thống)
================================================================================

📄 install.bat                  ← Cài đặt dependencies (lần đầu)
   - Tạo virtual environment
   - Cài pip packages
   - Ready to run

📄 run_gui.bat                  ← ⭐ CHẠY HỆ THỐNG (GUI + Server)
   - Khởi động Flask server
   - Mở GUI Tkinter
   - Khuyến nghị nhất

📄 run.bat                      ← Chạy chỉ Flask server
   - http://localhost:5000
   - Không GUI

📄 run.sh                       ← Linux/Mac script
   - Alternative cho run.bat

📄 requirements.txt             ← Python dependencies
   - Flask==2.3.3
   - opencv-python==4.8.0.76
   - ultralytics==8.0.187
   - qrcode==7.4.2
   - Pillow>=10.1.0
   - requests==2.31.0
   - werkzeug==2.3.7

================================================================================
🖥️ GUI APPLICATION (GUI Tkinter)
================================================================================

📄 gui_app.py                   ← Main GUI application (500+ lines)
   
   Modules:
   ├── ParkingGUI
   │   ├── setup_ui()           - Create all tabs
   │   ├── tab_dashboard()      - Statistics
   │   ├── tab_vehicles()       - Vehicle list
   │   ├── tab_lift_control()   - Motor/Servo
   │   ├── tab_camera()         - YOLOv8
   │   ├── tab_settings()       - Config
   │   └── api_call()           - HTTP requests
   │
   ├── api_call()               - Generic API caller
   ├── refresh_data()           - Update dashboard
   ├── load_vehicles()          - List parked cars
   ├── load_cameras()           - Load camera list
   ├── search_vehicle()         - Find by plate
   ├── move_to_floor()          - Lift control
   ├── control_servo()          - Servo control
   ├── start_detection()        - YOLOv8
   └── save_settings()          - Save config

================================================================================
🔧 FLASK BACKEND (Web Server & API)
================================================================================

📁 app/                         ← Main Flask application

📄 app/__init__.py              ← Flask app + Routes (400+ lines)
   - Flask initialization
   - Database init
   - 20+ API endpoints
   
   Routes:
   ├── GET  /                   - Home page
   ├── GET  /dashboard          - Admin dashboard
   ├── GET  /admin/setup        - Setup wizard
   │
   ├── API: Vehicle
   │   ├── GET  /api/vehicles/parked
   │   ├── GET  /api/vehicle/search?plate=X
   │   └── POST /api/retrieve
   │
   ├── API: Lift Control
   │   ├── POST /api/move_to_floor
   │   ├── GET  /api/servo
   │   └── POST /api/home
   │
   ├── API: Detection
   │   ├── POST /api/detection/start
   │   ├── POST /api/detection/stop
   │   └── GET  /api/detection/result
   │
   ├── API: Config
   │   ├── GET  /api/config/parking
   │   ├── POST /api/config/parking
   │   ├── GET  /api/cameras
   │   └── GET  /api/statistics
   │
   └── Error handlers
       ├── 404 not found
       └── 500 server error

📄 app/config.py                ← Configuration settings
   - YOLO weights path
   - ESP32 IP addresses
   - Parking configuration
   - Motor/Servo parameters

================================================================================
📦 APP MODELS (Database)
================================================================================

📁 app/models/

📄 database.py                  ← SQLite Database (300+ lines)
   
   Class: ParkingDatabase
   ├── __init__(db_path)
   ├── init_db()                - Create all tables
   ├── get_parking_config()
   ├── init_parking_config()
   │
   ├── add_vehicle()
   ├── get_vehicle_by_plate()
   ├── get_parked_vehicles()
   ├── checkout_vehicle()
   ├── remove_vehicle()
   │
   ├── occupy_slot()
   ├── release_slot()
   ├── get_available_slots()
   │
   ├── add_camera()
   ├── get_cameras()
   ├── select_camera()
   │
   ├── add_device()
   ├── get_devices()
   ├── update_device_heartbeat()
   │
   ├── log_activity()
   ├── log_command()
   ├── get_activities()
   │
   └── get_statistics()         - Dashboard metrics

   Tables:
   ├── parking_config
   ├── vehicles
   ├── parking_slots
   ├── cameras
   ├── devices
   ├── activities
   └── device_commands

================================================================================
🛠️ APP UTILITIES (Modules)
================================================================================

📁 app/utils/

📄 plate_detection.py           ← YOLOv8 Detection (200+ lines)
   
   Class: PlateDetector
   ├── __init__(weights_path)
   ├── detect_from_image()
   ├── detect_from_frame()
   ├── draw_detections()
   └── get_detections()
   
   Class: CameraManager
   ├── add_camera()
   ├── select_camera()
   ├── get_cameras()
   └── get_frame()
   
   Class: DetectionPipeline
   ├── __init__()
   ├── process_frame()
   └── get_results()

📄 qr_manager.py                ← QR Code Management (100+ lines)
   
   Class: QRCodeManager
   ├── __init__(qr_folder)
   ├── generate_vehicle_qr()    - Create QR for car
   ├── get_qr_base64()          - Display in HTML
   ├── decode_qr()              - Read QR data
   └── create_retrieval_page()  - Generate HTML page
   
   Format: JSON in QR
   {
     "id": 1,
     "license_plate": "30A12345",
     "floor": 2,
     "slot": 3,
     "check_in_time": "2024-12-24T10:30:00"
   }

📄 esp32_controller.py          ← ESP32 Communication (150+ lines)
   
   Class: LiftController
   ├── __init__(ip, port)
   ├── move_to()
   ├── move_to_floor()
   ├── move_to_slot()
   ├── servo_deploy()
   ├── home()
   ├── get_status()
   └── set_speed()
   
   Class: LiftManager
   ├── __init__()
   ├── set_lift_config()
   ├── retrieve_vehicle()       - Auto sequence
   └── park_vehicle()           - Auto sequence

================================================================================
🌐 TEMPLATES (HTML Pages)
================================================================================

📁 app/templates/

📄 index.html                   ← User Web Page (Retrieval Interface)
   - License plate input
   - Vehicle info display
   - Retrieve button
   - Responsive design
   - Real-time updates
   
   JavaScript:
   ├── searchVehicle()
   ├── retrieveVehicle()
   └── updateUI()

📄 dashboard.html               ← Admin Dashboard
   - Vehicle statistics
   - Floor status
   - Active cameras
   - Recent activities
   - Configuration panel

📄 admin_setup.html             ← System Setup Page
   - Parking configuration
   - Camera setup
   - Lift calibration
   - Device management
   - Database operations

================================================================================
🎨 STATIC FILES (CSS & JavaScript)
================================================================================

📁 app/static/

📁 css/
   📄 style.css                 ← Global styling
      - Colors: #667eea, #764ba2
      - Responsive grid
      - Dark theme ready
      - Animation effects

📁 js/
   📄 main.js                   ← Main UI logic
      - API calls
      - Event handling
      - Form validation
      - Real-time updates

   📄 dashboard.js              ← Dashboard specific
      - Statistics updates
      - Chart rendering
      - Refresh intervals
      - Status monitoring

   📄 admin_setup.js            ← Setup wizard
      - Configuration UI
      - Validation
      - Configuration save/load
      - Test functions

📁 images/
   (Logo, icons if any)

================================================================================
📡 ESP32 FIRMWARE
================================================================================

📁 esp32/

📄 parking_lift.ino             ← ESP32 Main Firmware (376 lines)
   
   Purpose:
   - WiFi web server (port 80)
   - Stepper motor control (2x)
   - Servo motor control (1x)
   - HTTP API for Python server
   
   Includes:
   ├── WiFi connection
   ├── Async Web Server
   ├── AccelStepper library
   ├── ESP32Servo library
   └── EEPROM storage
   
   Web Routes:
   ├── /test                    - Health check
   ├── /status                  - Get current position
   ├── /setSA                   - Set speed/acceleration
   ├── /moveToFloor             - Move to floor
   ├── /servo                   - Control servo
   └── /home                    - Return to home
   
   Motor Control:
   ├── motor1_step()            - Vertical movement
   ├── motor2_step()            - Horizontal movement
   ├── move_to_floor()          - Full floor move
   ├── move_to_slot()           - Floor + Slot
   └── home_position()          - Return home
   
   Servo Control:
   ├── servo_deploy()           - 0° = retract, 180° = deploy
   └── pallet control
   
   Configuration:
   - GPIO 26/27: Motor 1
   - GPIO 32/33: Motor 2
   - GPIO 14: Servo
   - WiFi SSID/Password: Edit before upload
   
   Setup Steps:
   1. Arduino IDE
   2. Install ESP32 board
   3. Install libraries
   4. Edit WiFi settings
   5. Upload to ESP32

📄 libraries.txt                ← Required Arduino libraries
   - AccelStepper by Mike McCauley
   - ESP32Servo by Kevin Harrington
   - AsyncTCP by me-no-dev
   - ESPAsyncWebServer by me-no-dev

================================================================================
💾 DATABASE
================================================================================

📄 parking.db                   ← SQLite Database File
   (Auto-created on first run)
   
   Tables:
   ├── parking_config           - System configuration
   ├── vehicles                 - Parked vehicles
   ├── parking_slots            - Slot status
   ├── cameras                  - Camera list
   ├── devices                  - ESP32 devices
   ├── activities               - Action log
   └── device_commands          - Command log

📁 qrcodes/                     ← Generated QR Codes
   (Auto-created)
   - QR images saved here

📁 uploads/                     ← Temporary Files
   (Auto-created)
   - Detection images
   - Log files

================================================================================
⚙️ CONFIGURATION
================================================================================

📄 config.py                    ← Main Configuration
   - Database path
   - Flask settings
   - YOLO weights path
   - ESP32 IP addresses
   - Motor parameters
   - Timeout values

================================================================================
📊 DATA STRUCTURES
================================================================================

DATABASE SCHEMA:

vehicles (Xe)
├── id (int, primary key)
├── license_plate (str, unique)
├── owner_name (str)
├── floor (int)
├── slot_number (int)
├── check_in_time (datetime)
├── check_out_time (datetime, nullable)
├── status (str: 'parked'|'left')
└── notes (str)

parking_slots (Chỗ đỗ)
├── id (int, primary key)
├── floor (int)
├── slot_number (int)
├── status (str: 'available'|'occupied'|'maintenance')
├── vehicle_id (int, foreign key)
└── last_updated (datetime)

parking_config (Cấu hình)
├── id (int, primary key)
├── name (str)
├── total_floors (int)
├── parking_spaces_per_floor (json)
└── created_at (datetime)

cameras (Camera)
├── id (int, primary key)
├── camera_id (str, unique)
├── camera_name (str)
├── source (str)
└── active (bool)

devices (Thiết bị)
├── id (int, primary key)
├── device_id (str, unique)
├── device_type (str)
├── ip_address (str)
├── last_heartbeat (datetime)
└── status (str: 'online'|'offline')

activities (Nhật ký)
├── id (int, primary key)
├── vehicle_id (int, foreign key)
├── action (str)
├── timestamp (datetime)
└── details (json)

device_commands (Lệnh)
├── id (int, primary key)
├── device_id (int, foreign key)
├── command (str)
├── parameters (json)
├── timestamp (datetime)
└── response (json)

================================================================================
📝 API ENDPOINTS
================================================================================

USER ROUTES:
GET  /                          Home page
GET  /api/vehicle/search?plate=X   Find vehicle
POST /api/retrieve              Retrieve vehicle
GET  /api/statistics            System statistics

ADMIN ROUTES:
GET  /dashboard                 Admin dashboard
GET  /admin/setup               Setup wizard
GET  /api/vehicles/parked       Parked vehicles list

LIFT CONTROL:
POST /api/move_to_floor         Move lift to floor
GET  /api/servo?angle=180       Control servo

DETECTION:
POST /api/detection/start       Start YOLOv8
POST /api/detection/stop        Stop detection
GET  /api/detection/result      Get results

CONFIGURATION:
GET  /api/config/parking        Get config
POST /api/config/parking        Update config
GET  /api/cameras               Camera list
POST /api/cameras               Add camera

SYSTEM:
GET  /api/devices               Device list
POST /api/devices/heartbeat/<id>   Device heartbeat
GET  /api/statistics            Dashboard stats

================================================================================
📋 SUMMARY
================================================================================

Total Files:     30+
Total Lines:     2000+
Database Tables: 7
API Endpoints:   20+
GUI Tabs:        5
Languages:       Python, JavaScript, C++

CORE FILES (Important):
- gui_app.py (GUI)
- app/__init__.py (API)
- app/models/database.py (DB)
- esp32/parking_lift.ino (Firmware)

RUN FILES:
- install.bat (Setup)
- run_gui.bat (Start)

DOC FILES:
- START_HERE.md (Begin)
- QUICK_START.md (5 min)
- ARCHITECTURE.md (Deep dive)

================================================================================
🎯 FILE HIERARCHY
================================================================================

ROOT
├── 📄 CHẠY TẠI ĐÂY
│   ├── run_gui.bat          ← ⭐ Start here
│   ├── install.bat
│   └── run.bat
│
├── 📄 ĐỌC TẠI ĐÂY
│   ├── START_HERE.md        ← ⭐ Welcome
│   ├── QUICK_START.md       ← 5 minutes
│   ├── README_GUI.md        ← GUI guide
│   ├── ARCHITECTURE.md      ← Design
│   └── ESP32_SETUP.md       ← Hardware
│
├── 🖥️ GUI
│   └── gui_app.py
│
├── 🌐 WEB SERVER
│   └── app/
│       ├── __init__.py      (Routes)
│       ├── config.py        (Config)
│       ├── models/
│       │   └── database.py  (Database)
│       ├── utils/
│       │   ├── plate_detection.py
│       │   ├── qr_manager.py
│       │   └── esp32_controller.py
│       ├── templates/       (HTML)
│       └── static/          (CSS/JS)
│
├── 📡 HARDWARE
│   └── esp32/
│       └── parking_lift.ino
│
└── 📦 DATA
    ├── parking.db
    ├── qrcodes/
    └── uploads/

================================================================================

✅ All files listed above.
⭐ Start with: run_gui.bat or START_HERE.md
📚 Full docs at: QUICK_START.md or README_GUI.md

Last Updated: 2024-12-24
Status: Production Ready
