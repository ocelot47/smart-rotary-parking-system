import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional, Tuple

class ParkingDatabase:
    """Quản lý database SQLite cho hệ thống bãi đỗ xe"""
    
    def __init__(self, db_path: str = 'parking.db'):
        self.db_path = db_path
        self.init_db()
    
    def get_connection(self):
        """Lấy kết nối đến database"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        """Khởi tạo các bảng cơ sở dữ liệu"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Bảng cấu hình bãi đỗ
        cursor.execute('''CREATE TABLE IF NOT EXISTS parking_config (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            total_floors INTEGER DEFAULT 3,
            parking_spaces_per_floor TEXT,
            entrance_floor INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        
        # Bảng vị trí xe
        cursor.execute('''CREATE TABLE IF NOT EXISTS parking_slots (
            id INTEGER PRIMARY KEY,
            floor INTEGER NOT NULL,
            slot_number INTEGER NOT NULL,
            is_occupied BOOLEAN DEFAULT 0,
            position_x REAL,
            position_y REAL,
            position_z REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(floor, slot_number)
        )''')
        
        # Bảng xe đỗ
        cursor.execute('''CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY,
            license_plate TEXT NOT NULL UNIQUE,
            owner_name TEXT,
            owner_phone TEXT,
            vehicle_type TEXT,
            parking_slot_id INTEGER,
            floor INTEGER,
            slot_number INTEGER,
            check_in_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            check_out_time TIMESTAMP,
            entry_image_path TEXT,
            qr_code_path TEXT,
            status TEXT DEFAULT 'parked',
            camera_id TEXT,
            detection_confidence REAL,
            notes TEXT,
            FOREIGN KEY(parking_slot_id) REFERENCES parking_slots(id)
        )''')
        
        # Bảng hoạt động
        cursor.execute('''CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY,
            vehicle_id INTEGER,
            activity_type TEXT,
            description TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            details TEXT,
            FOREIGN KEY(vehicle_id) REFERENCES vehicles(id)
        )''')
        
        # Bảng camera
        cursor.execute('''CREATE TABLE IF NOT EXISTS cameras (
            id INTEGER PRIMARY KEY,
            camera_id TEXT UNIQUE NOT NULL,
            camera_name TEXT NOT NULL,
            location TEXT,
            is_active BOOLEAN DEFAULT 1,
            camera_type TEXT,
            stream_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        
        # Bảng thiết bị điều khiển
        cursor.execute('''CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY,
            device_id TEXT UNIQUE NOT NULL,
            device_type TEXT,
            floor INTEGER,
            description TEXT,
            is_connected BOOLEAN DEFAULT 0,
            last_heartbeat TIMESTAMP,
            ip_address TEXT,
            port INTEGER,
            config TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        
        # Bảng lịch sử điều khiển
        cursor.execute('''CREATE TABLE IF NOT EXISTS device_commands (
            id INTEGER PRIMARY KEY,
            device_id TEXT,
            floor INTEGER,
            command TEXT,
            parameters TEXT,
            status TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            response TEXT
        )''')
        
        conn.commit()
        conn.close()
    
    # ===== PARKING CONFIG =====
    def init_parking_config(self, name: str, total_floors: int = 3, 
                           parking_spaces_per_floor: List[int] = None):
        """Khởi tạo cấu hình bãi đỗ"""
        if parking_spaces_per_floor is None:
            parking_spaces_per_floor = [0, 5, 5]  # Tầng 1 là nơi vào, tầng 2-3 có 5 slot
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM parking_config')
        cursor.execute('''INSERT INTO parking_config 
            (name, total_floors, parking_spaces_per_floor, entrance_floor)
            VALUES (?, ?, ?, ?)''',
            (name, total_floors, json.dumps(parking_spaces_per_floor), 1))
        
        # Tạo parking slots
        cursor.execute('DELETE FROM parking_slots')
        slot_id = 1
        for floor in range(1, total_floors + 1):
            num_slots = parking_spaces_per_floor[floor - 1] if floor <= len(parking_spaces_per_floor) else 0
            for slot in range(1, num_slots + 1):
                cursor.execute('''INSERT INTO parking_slots 
                    (floor, slot_number, is_occupied)
                    VALUES (?, ?, 0)''',
                    (floor, slot))
        
        conn.commit()
        conn.close()
        return True
    
    def get_parking_config(self) -> Optional[Dict]:
        """Lấy cấu hình bãi đỗ"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM parking_config LIMIT 1')
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    # ===== PARKING SLOTS =====
    def get_available_slots(self, floor: Optional[int] = None) -> List[Dict]:
        """Lấy danh sách slot trống"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if floor:
            cursor.execute('''SELECT * FROM parking_slots 
                            WHERE is_occupied = 0 AND floor = ?
                            ORDER BY slot_number''', (floor,))
        else:
            cursor.execute('''SELECT * FROM parking_slots 
                            WHERE is_occupied = 0
                            ORDER BY floor, slot_number''')
        
        slots = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return slots
    
    def get_slots_by_floor(self, floor: int) -> List[Dict]:
        """Lấy tất cả slot của một tầng"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''SELECT * FROM parking_slots 
                        WHERE floor = ?
                        ORDER BY slot_number''', (floor,))
        slots = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return slots
    
    def occupy_slot(self, slot_id: int, vehicle_id: int) -> bool:
        """Chiếm giữ một slot"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''UPDATE parking_slots SET is_occupied = 1 
                        WHERE id = ?''', (slot_id,))
        conn.commit()
        conn.close()
        return True
    
    def release_slot(self, slot_id: int) -> bool:
        """Giải phóng một slot"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''UPDATE parking_slots SET is_occupied = 0 
                        WHERE id = ?''', (slot_id,))
        conn.commit()
        conn.close()
        return True
    
    # ===== VEHICLES =====
    def add_vehicle(self, license_plate: str, owner_name: str = None, 
                   owner_phone: str = None, vehicle_type: str = None,
                   floor: int = None, slot_number: int = None,
                   entry_image_path: str = None, qr_code_path: str = None,
                   camera_id: str = None, detection_confidence: float = None) -> int:
        """Thêm xe mới vào database"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Tìm slot trống
        if not floor:
            available = self.get_available_slots()
            if not available:
                conn.close()
                return -1
            slot = available[0]
            floor = slot['floor']
            slot_number = slot['slot_number']
            slot_id = slot['id']
        else:
            slot = self.get_slot_by_position(floor, slot_number)
            if not slot:
                conn.close()
                return -1
            slot_id = slot['id']
        
        cursor.execute('''INSERT INTO vehicles 
            (license_plate, owner_name, owner_phone, vehicle_type, 
             parking_slot_id, floor, slot_number, entry_image_path, 
             qr_code_path, camera_id, detection_confidence, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (license_plate, owner_name, owner_phone, vehicle_type,
             slot_id, floor, slot_number, entry_image_path,
             qr_code_path, camera_id, detection_confidence, 'parked'))
        
        vehicle_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        # Chiếm giữ slot
        self.occupy_slot(slot_id, vehicle_id)
        
        return vehicle_id
    
    def get_vehicle_by_plate(self, license_plate: str) -> Optional[Dict]:
        """Lấy thông tin xe theo biển số"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM vehicles WHERE license_plate = ?', (license_plate,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_parked_vehicles(self) -> List[Dict]:
        """Lấy danh sách xe đang đỗ"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''SELECT * FROM vehicles WHERE status = 'parked'
                        ORDER BY check_in_time DESC''')
        vehicles = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return vehicles
    
    def checkout_vehicle(self, vehicle_id: int) -> bool:
        """Xe rời khỏi bãi"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT parking_slot_id, floor FROM vehicles WHERE id = ?', (vehicle_id,))
        row = cursor.fetchone()
        
        if row:
            cursor.execute('''UPDATE vehicles SET status = 'left', check_out_time = ?
                            WHERE id = ?''',
                (datetime.now(), vehicle_id))
            
            # Giải phóng slot
            self.release_slot(row['parking_slot_id'])
            
            conn.commit()
        
        conn.close()
        return True
    
    def get_slot_by_position(self, floor: int, slot_number: int) -> Optional[Dict]:
        """Lấy slot theo vị trí (tầng, số slot)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''SELECT * FROM parking_slots 
                        WHERE floor = ? AND slot_number = ?''',
                      (floor, slot_number))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    # ===== ACTIVITIES =====
    def log_activity(self, vehicle_id: int, activity_type: str, 
                    description: str = None, details: str = None) -> bool:
        """Ghi lại hoạt động"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO activities 
            (vehicle_id, activity_type, description, details)
            VALUES (?, ?, ?, ?)''',
            (vehicle_id, activity_type, description, details))
        conn.commit()
        conn.close()
        return True
    
    # ===== CAMERAS =====
    def add_camera(self, camera_id: str, camera_name: str, 
                  location: str = None, camera_type: str = None,
                  stream_url: str = None) -> bool:
        """Thêm camera"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO cameras 
            (camera_id, camera_name, location, camera_type, stream_url)
            VALUES (?, ?, ?, ?, ?)''',
            (camera_id, camera_name, location, camera_type, stream_url))
        conn.commit()
        conn.close()
        return True
    
    def get_cameras(self, active_only: bool = True) -> List[Dict]:
        """Lấy danh sách camera"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if active_only:
            cursor.execute('SELECT * FROM cameras WHERE is_active = 1')
        else:
            cursor.execute('SELECT * FROM cameras')
        
        cameras = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return cameras
    
    # ===== DEVICES =====
    def add_device(self, device_id: str, device_type: str, floor: int = None,
                  description: str = None, ip_address: str = None, 
                  port: int = None, config: Dict = None) -> bool:
        """Thêm thiết bị"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO devices 
            (device_id, device_type, floor, description, ip_address, port, config)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (device_id, device_type, floor, description, ip_address, 
             port, json.dumps(config) if config else None))
        conn.commit()
        conn.close()
        return True
    
    def get_devices(self, device_type: str = None, floor: int = None) -> List[Dict]:
        """Lấy danh sách thiết bị"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        query = 'SELECT * FROM devices WHERE 1=1'
        params = []
        
        if device_type:
            query += ' AND device_type = ?'
            params.append(device_type)
        
        if floor:
            query += ' AND floor = ?'
            params.append(floor)
        
        cursor.execute(query, params)
        devices = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return devices
    
    def update_device_heartbeat(self, device_id: str, is_connected: bool = True) -> bool:
        """Cập nhật heartbeat của thiết bị"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''UPDATE devices SET last_heartbeat = ?, is_connected = ?
                        WHERE device_id = ?''',
            (datetime.now(), is_connected, device_id))
        conn.commit()
        conn.close()
        return True
    
    # ===== DEVICE COMMANDS =====
    def log_command(self, device_id: str, floor: int, command: str, 
                   parameters: Dict = None, status: str = 'pending',
                   response: str = None) -> int:
        """Ghi lại lệnh gửi đến thiết bị"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO device_commands 
            (device_id, floor, command, parameters, status, response)
            VALUES (?, ?, ?, ?, ?, ?)''',
            (device_id, floor, command, json.dumps(parameters) if parameters else None,
             status, response))
        command_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return command_id
    
    def get_statistics(self) -> Dict:
        """Lấy thống kê"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # Tổng xe đang đỗ
        cursor.execute('SELECT COUNT(*) as count FROM vehicles WHERE status = "parked"')
        stats['parked_vehicles'] = cursor.fetchone()['count']
        
        # Slot trống
        cursor.execute('SELECT COUNT(*) as count FROM parking_slots WHERE is_occupied = 0')
        stats['available_slots'] = cursor.fetchone()['count']
        
        # Xe đã rời
        cursor.execute('SELECT COUNT(*) as count FROM vehicles WHERE status = "left"')
        stats['left_vehicles'] = cursor.fetchone()['count']
        
        # Theo tầng
        cursor.execute('''SELECT floor, COUNT(*) as count FROM vehicles 
                        WHERE status = "parked" GROUP BY floor''')
        stats['parked_by_floor'] = {row['floor']: row['count'] for row in cursor.fetchall()}
        
        conn.close()
        return stats
