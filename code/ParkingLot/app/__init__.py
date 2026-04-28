from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import os
import logging
from datetime import datetime
from pathlib import Path
import cv2
from threading import Thread
import time

# Import các modules tự tạo
from .models.database import ParkingDatabase
from .utils.plate_detection import PlateDetector, CameraManager, DetectionPipeline
from .utils.qr_manager import QRCodeManager
from .utils.esp32_controller import LiftController, LiftManager

# Cấu hình logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Khởi tạo Flask app
app_dir = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, 
           template_folder=os.path.join(app_dir, 'templates'),
           static_folder=os.path.join(app_dir, 'static'))
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ALLOWED_EXTENSIONS'] = {'jpg', 'jpeg', 'png', 'gif'}

# Tạo folder upload nếu chưa có
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ===== KHỞI TẠO CÁC MODULES =====

# Database
db = ParkingDatabase('parking.db')

# QR Manager
qr_manager = QRCodeManager('qrcodes')

# Lift Manager
lift_manager = LiftManager()

# Detection Pipeline
detector = None
detection_thread = None

# ===== UTILITY FUNCTIONS =====

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def initialize_parking():
    """Khởi tạo cấu hình bãi đỗ mặc định"""
    config = db.get_parking_config()
    if not config:
        db.init_parking_config(
            name="Bãi Đỗ Xe Tầng Tròn",
            total_floors=3,
            parking_spaces_per_floor=[0, 5, 5]  # Tầng 1: entrance, 2-3: parking
        )
        logger.info("Parking config initialized")

def initialize_cameras_config():
    """Khởi tạo danh sách camera từ database"""
    cameras = db.get_cameras()
    if not cameras:
        # Thêm camera mặc định
        db.add_camera('camera_0', '0', 'Webcam mặc định')
        logger.info("Default camera added")

# ===== ROUTE: HOME & DASHBOARD =====

@app.route('/')
def index():
    """Trang chủ"""
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    """Dashboard quản lý"""
    stats = db.get_statistics()
    config = db.get_parking_config()
    return render_template('dashboard.html', 
                         stats=stats, 
                         config=config)

@app.route('/admin/setup')
def admin_setup():
    """Trang setup hệ thống"""
    return render_template('admin_setup.html')

# ===== ROUTE: API CONFIGURATION =====

@app.route('/api/config/parking', methods=['GET'])
def get_parking_config():
    """Lấy cấu hình bãi đỗ"""
    config = db.get_parking_config()
    return jsonify(config) if config else jsonify({'error': 'Not configured'}), 404

@app.route('/api/config/parking', methods=['POST'])
def set_parking_config():
    """Cài đặt cấu hình bãi đỗ"""
    data = request.json
    try:
        db.init_parking_config(
            name=data.get('name', 'Bãi Đỗ Xe'),
            total_floors=int(data.get('total_floors', 3)),
            parking_spaces_per_floor=data.get('parking_spaces_per_floor', [0, 5, 5])
        )
        return jsonify({'success': True, 'message': 'Cấu hình đã được lưu'})
    except Exception as e:
        logger.error(f"Error setting parking config: {e}")
        return jsonify({'error': str(e)}), 400

@app.route('/api/config/lift', methods=['POST'])
def configure_lift():
    """Cấu hình lift"""
    data = request.json
    try:
        floor = data.get('floor')
        ip_address = data.get('ip_address')
        port = data.get('port', 80)
        
        success = lift_manager.add_lift(floor, ip_address, port)
        
        if success:
            # Lưu device vào database
            db.add_device(
                device_id=f"lift_{floor}",
                device_type="lift",
                floor=floor,
                description=f"Lift tầng {floor}",
                ip_address=ip_address,
                port=port
            )
            return jsonify({'success': True, 'message': f'Lift tầng {floor} đã được cấu hình'})
        else:
            return jsonify({'error': 'Không thể kết nối đến lift'}), 400
    
    except Exception as e:
        logger.error(f"Error configuring lift: {e}")
        return jsonify({'error': str(e)}), 400

@app.route('/api/config/floor', methods=['POST'])
def configure_floor():
    """Cấu hình tầng"""
    data = request.json
    try:
        floor = data.get('floor')
        steps_to_floor = data.get('steps_to_floor')
        slot_positions = data.get('slot_positions', {})
        
        lift_manager.set_floor_config(floor, steps_to_floor, slot_positions)
        
        return jsonify({'success': True, 'message': f'Tầng {floor} đã được cấu hình'})
    
    except Exception as e:
        logger.error(f"Error configuring floor: {e}")
        return jsonify({'error': str(e)}), 400

# ===== ROUTE: CAMERA & DETECTION =====

@app.route('/api/cameras', methods=['GET'])
def get_cameras():
    """Lấy danh sách camera"""
    cameras = db.get_cameras()
    return jsonify(cameras)

@app.route('/api/cameras', methods=['POST'])
def add_camera():
    """Thêm camera"""
    data = request.json
    try:
        db.add_camera(
            camera_id=data.get('camera_id'),
            camera_name=data.get('camera_name'),
            location=data.get('location'),
            camera_type=data.get('camera_type', 'usb'),
            stream_url=data.get('stream_url')
        )
        return jsonify({'success': True, 'message': 'Camera đã được thêm'})
    except Exception as e:
        logger.error(f"Error adding camera: {e}")
        return jsonify({'error': str(e)}), 400

@app.route('/api/camera/select/<camera_id>', methods=['POST'])
def select_camera(camera_id):
    """Chọn camera hoạt động"""
    global detector
    try:
        if detector:
            detector.camera_manager.select_camera(camera_id)
            return jsonify({'success': True, 'message': f'Đã chọn camera {camera_id}'})
        return jsonify({'error': 'Detection pipeline chưa khởi tạo'}), 400
    except Exception as e:
        logger.error(f"Error selecting camera: {e}")
        return jsonify({'error': str(e)}), 400

@app.route('/api/detection/start', methods=['POST'])
def start_detection():
    """Bắt đầu nhận diện"""
    global detector
    try:
        if detector:
            return jsonify({'success': True, 'message': 'Detection đã được bắt đầu'})
        
        # Khởi tạo detector
        weights_path = request.json.get('weights_path', '../train2/weights/best.pt')
        if not os.path.exists(weights_path):
            return jsonify({'error': f'Weights file not found: {weights_path}'}), 400
        
        detector = DetectionPipeline(weights_path)
        
        # Khởi tạo camera
        cameras_config = request.json.get('cameras', [{'id': 'camera_0', 'source': 0, 'name': 'Default'}])
        detector.initialize_cameras(cameras_config)
        
        # Chọn camera đầu tiên
        if detector.camera_manager.cameras:
            first_camera = list(detector.camera_manager.cameras.keys())[0]
            detector.camera_manager.select_camera(first_camera)
        
        return jsonify({'success': True, 'message': 'Detection started'})
    
    except Exception as e:
        logger.error(f"Error starting detection: {e}")
        return jsonify({'error': str(e)}), 400

@app.route('/api/detection/detect', methods=['POST'])
def detect_plate():
    """Nhận diện biển số từ upload hoặc camera"""
    global detector
    try:
        if not detector:
            return jsonify({'error': 'Detection pipeline not initialized'}), 400
        
        # Nếu có file upload
        if 'image' in request.files:
            file = request.files['image']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                # Detect từ file
                detections = detector.detector.detect_from_image(filepath)
            else:
                return jsonify({'error': 'Invalid file'}), 400
        else:
            # Detect từ camera
            detections = detector.detect_from_selected_camera()
        
        return jsonify({
            'success': True,
            'detections': len(detections),
            'data': [
                {
                    'bbox': d['bbox'],
                    'confidence': d['confidence']
                }
                for d in detections
            ]
        })
    
    except Exception as e:
        logger.error(f"Error detecting plate: {e}")
        return jsonify({'error': str(e)}), 400

# ===== ROUTE: VEHICLE MANAGEMENT =====

@app.route('/api/vehicle/checkin', methods=['POST'])
def vehicle_checkin():
    """Xe vào bãi"""
    data = request.json
    try:
        license_plate = data.get('license_plate')
        
        # Kiểm tra xe đã có trong hệ thống
        existing = db.get_vehicle_by_plate(license_plate)
        if existing and existing.get('status') == 'parked':
            return jsonify({'error': f'Xe {license_plate} đã đỗ trong bãi'}), 400
        
        # Kiểm tra slot trống
        available_slots = db.get_available_slots()
        if not available_slots:
            return jsonify({'error': 'Bãi đỗ hết chỗ!'}), 400
        
        # Chọn slot tầng 2 hoặc 3 (không phải tầng 1)
        slot = None
        for s in available_slots:
            if s['floor'] in [2, 3]:
                slot = s
                break
        
        if not slot:
            return jsonify({'error': 'Không có slot trống ở tầng 2-3'}), 400
        
        # Thêm xe vào database
        vehicle_id = db.add_vehicle(
            license_plate=license_plate,
            owner_name=data.get('owner_name'),
            owner_phone=data.get('owner_phone'),
            vehicle_type=data.get('vehicle_type', 'car'),
            floor=slot['floor'],
            slot_number=slot['slot_number'],
            entry_image_path=data.get('image_path'),
            camera_id=data.get('camera_id'),
            detection_confidence=data.get('confidence')
        )
        
        if vehicle_id > 0:
            # Ghi log hoạt động
            db.log_activity(vehicle_id, 'check_in', 
                           f'Xe vào tầng {slot["floor"]}, slot {slot["slot_number"]}')
            
            # Tạo QR code
            vehicle_info = db.get_vehicle_by_plate(license_plate)
            qr_path = qr_manager.generate_vehicle_qr(vehicle_info)
            
            # Cập nhật QR path
            # (Cần thêm hàm update_vehicle_qr vào database)
            
            return jsonify({
                'success': True,
                'vehicle_id': vehicle_id,
                'message': f'Xe đã vào bãi. Tầng {slot["floor"]}, Slot {slot["slot_number"]}',
                'floor': slot['floor'],
                'slot': slot['slot_number'],
                'qr_code': qr_path
            })
        else:
            return jsonify({'error': 'Lỗi thêm xe vào database'}), 500
    
    except Exception as e:
        logger.error(f"Error in vehicle check-in: {e}")
        return jsonify({'error': str(e)}), 400

@app.route('/api/vehicle/search', methods=['GET'])
def search_vehicle():
    """Tìm xe theo biển số"""
    license_plate = request.args.get('plate', '').strip().upper()
    
    if not license_plate:
        return jsonify({'error': 'Vui lòng nhập biển số xe'}), 400
    
    vehicle = db.get_vehicle_by_plate(license_plate)
    
    if vehicle and vehicle.get('status') == 'parked':
        return jsonify({
            'success': True,
            'vehicle': {
                'id': vehicle.get('id'),
                'license_plate': vehicle.get('license_plate'),
                'floor': vehicle.get('floor'),
                'slot_number': vehicle.get('slot_number'),
                'check_in_time': vehicle.get('check_in_time'),
                'owner_name': vehicle.get('owner_name')
            }
        })
    else:
        return jsonify({'error': 'Xe không tìm thấy hoặc đã rời bãi'}), 404

@app.route('/api/retrieve', methods=['POST'])
def retrieve_vehicle():
    """Lấy xe ra"""
    data = request.json
    try:
        vehicle_id = data.get('vehicle_id')
        
        vehicle = db.get_vehicle_by_plate(license_plate='')  # Cần update để lấy theo ID
        if not vehicle or vehicle.get('status') != 'parked':
            return jsonify({'error': 'Xe không tìm thấy hoặc đã rời'}), 404
        
        floor = vehicle.get('floor')
        slot = vehicle.get('slot_number')
        
        # Gửi lệnh điều khiển lift
        if lift_manager.retrieve_vehicle(floor, slot):
            db.checkout_vehicle(vehicle_id)
            db.log_activity(vehicle_id, 'check_out', 'Xe rời bãi')
            
            return jsonify({
                'success': True,
                'message': f'Xe tầng {floor}, slot {slot} sẵn sàng lấy'
            })
        else:
            return jsonify({'error': 'Lỗi điều khiển lift'}), 500
    
    except Exception as e:
        logger.error(f"Error retrieving vehicle: {e}")
        return jsonify({'error': str(e)}), 400

@app.route('/api/vehicles/parked', methods=['GET'])
def get_parked_vehicles():
    """Lấy danh sách xe đang đỗ"""
    vehicles = db.get_parked_vehicles()
    return jsonify(vehicles)

@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """Lấy thống kê"""
    stats = db.get_statistics()
    return jsonify(stats)

# ===== ROUTE: QR CODE =====

@app.route('/retrieve/<int:vehicle_id>')
def retrieve_page(vehicle_id):
    """Trang quét QR để lấy xe"""
    # Cần cập nhật database để lấy vehicle theo ID
    try:
        # Tìm kiếm vehicle
        parked = db.get_parked_vehicles()
        vehicle = None
        for v in parked:
            if v.get('id') == vehicle_id:
                vehicle = v
                break
        
        if not vehicle:
            return "Xe không tìm thấy", 404
        
        html = qr_manager.create_retrieval_page(vehicle, request.host_url)
        return html
    
    except Exception as e:
        logger.error(f"Error in retrieve page: {e}")
        return f"Lỗi: {str(e)}", 500

# ===== ROUTE: ADMIN =====

@app.route('/api/devices', methods=['GET'])
def get_devices():
    """Lấy danh sách thiết bị"""
    devices = db.get_devices()
    return jsonify(devices)

@app.route('/api/devices/heartbeat/<device_id>', methods=['POST'])
def device_heartbeat(device_id):
    """Cập nhật heartbeat thiết bị"""
    try:
        db.update_device_heartbeat(device_id, True)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# ===== ROUTE: LIFT CONTROL (cho GUI) =====

@app.route('/api/move_to_floor', methods=['POST'])
def move_to_floor():
    """Di chuyển đến tầng và slot"""
    try:
        data = request.json or {}
        floor = data.get('floor', 2)
        slot = data.get('slot', 1)
        
        logger.info(f"Moving to floor {floor}, slot {slot}")
        # Thêm logic điều khiển lift
        
        return jsonify({'success': True, 'message': f'Đang di chuyển đến Tầng {floor}'})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/servo', methods=['GET', 'POST'])
def servo_control():
    """Điều khiển servo"""
    try:
        angle = request.args.get('angle', 0) or request.json.get('angle', 0)
        angle = int(angle)
        
        logger.info(f"Servo angle: {angle}°")
        # Thêm logic điều khiển servo
        
        action = "Thò Ra" if angle > 90 else "Rút Vào"
        return jsonify({'success': True, 'message': action, 'angle': angle})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# ===== ROUTE: DETECTION (cho GUI) =====

@app.route('/api/detection/start', methods=['POST'])
def start_detection():
    """Bắt đầu detection"""
    global detector, detection_thread
    
    try:
        data = request.json or {}
        weights_path = data.get('weights_path', '../train2/weights/best.pt')
        
        from .utils.plate_detection import PlateDetector
        detector = PlateDetector(weights_path)
        
        logger.info("Detection started")
        return jsonify({'success': True, 'message': 'Detection khởi động'})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/detection/stop', methods=['POST'])
def stop_detection():
    """Dừng detection"""
    global detector
    try:
        detector = None
        logger.info("Detection stopped")
        return jsonify({'success': True, 'message': 'Detection đã dừng'})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/detection/result', methods=['GET'])
def detection_result():
    """Lấy kết quả detection"""
    try:
        if detector:
            return jsonify({'success': True, 'detecting': True})
        return jsonify({'success': True, 'detecting': False})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# ===== ERROR HANDLER =====

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def server_error(e):
    logger.error(f"Server error: {e}")
    return jsonify({'error': 'Server error'}), 500

# ===== MAIN =====

if __name__ == '__main__':
    logger.info("Initializing Parking Lot System...")
    
    initialize_parking()
    initialize_cameras_config()
    
    logger.info("Starting Flask server...")
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
