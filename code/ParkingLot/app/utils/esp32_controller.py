import requests
import json
import logging
from typing import Dict, Optional, Tuple
from enum import Enum
import time

logger = logging.getLogger(__name__)

class DeviceType(Enum):
    """Loại thiết bị"""
    LIFT = "lift"
    SERVO = "servo"
    STEPPER = "stepper"
    SENSOR = "sensor"

class LiftController:
    """Điều khiển hệ thống nâng xe (lift) - tương tác với ESP32"""
    
    def __init__(self, ip_address: str, port: int = 80):
        """
        Khởi tạo controller
        
        Args:
            ip_address: IP của ESP32
            port: Port (mặc định 80)
        """
        self.ip_address = ip_address
        self.port = port
        self.base_url = f"http://{ip_address}:{port}"
        self.timeout = 5.0
        self.is_connected = False
        self._test_connection()
    
    def _test_connection(self) -> bool:
        """Kiểm tra kết nối với ESP32"""
        try:
            response = requests.get(
                f"{self.base_url}/status",
                timeout=self.timeout
            )
            self.is_connected = response.status_code == 200
            logger.info(f"ESP32 connection: {self.is_connected}")
            return self.is_connected
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            self.is_connected = False
            return False
    
    # ===== STEPPER MOTOR COMMANDS =====
    
    def set_stepper_speed(self, motor: int, speed: float, acceleration: float) -> bool:
        """
        Cài đặt tốc độ stepper
        
        Args:
            motor: 1 hoặc 2
            speed: Tốc độ (µsteps/s)
            acceleration: Gia tốc (µsteps/s²)
        """
        try:
            params = {
                'm': motor,
                's': speed,
                'a': acceleration
            }
            response = requests.get(
                f"{self.base_url}/setSA",
                params=params,
                timeout=self.timeout
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error setting stepper speed: {e}")
            return False
    
    def move_stepper_to(self, motor: int, position: int) -> bool:
        """
        Di chuyển stepper đến vị trí cụ thể
        
        Args:
            motor: 1 hoặc 2
            position: Vị trí đích (microsteps)
        """
        try:
            params = {'m': motor, 'p': position}
            response = requests.get(
                f"{self.base_url}/goto",
                params=params,
                timeout=self.timeout
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error moving stepper: {e}")
            return False
    
    def jog_stepper(self, motor: int, direction: int, steps: int = 200) -> bool:
        """
        Điều khiển stepper từng bước
        
        Args:
            motor: 1 hoặc 2
            direction: 1 (phải) hoặc -1 (trái)
            steps: Số bước
        """
        try:
            # Trước tiên set jog step
            requests.get(
                f"{self.base_url}/setJog",
                params={'v': steps},
                timeout=self.timeout
            )
            
            # Rồi jog
            params = {'m': motor, 'dir': direction}
            response = requests.get(
                f"{self.base_url}/jog",
                params=params,
                timeout=self.timeout
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error jogging stepper: {e}")
            return False
    
    def home_stepper(self, motor: int) -> bool:
        """
        Đặt lại stepper về vị trí 0
        
        Args:
            motor: 1 hoặc 2
        """
        try:
            params = {'m': motor}
            response = requests.get(
                f"{self.base_url}/home",
                params=params,
                timeout=self.timeout
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error homing stepper: {e}")
            return False
    
    def stop_stepper(self, motor: int) -> bool:
        """
        Dừng stepper
        
        Args:
            motor: 1 hoặc 2
        """
        try:
            params = {'m': motor}
            response = requests.get(
                f"{self.base_url}/stop",
                params=params,
                timeout=self.timeout
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error stopping stepper: {e}")
            return False
    
    # ===== SERVO COMMANDS =====
    
    def set_servo_angle(self, angle: int) -> bool:
        """
        Điều khiển servo
        
        Args:
            angle: Góc (0-180)
        """
        try:
            if not 0 <= angle <= 180:
                logger.error(f"Invalid servo angle: {angle}")
                return False
            
            params = {'a': angle}
            response = requests.get(
                f"{self.base_url}/servo",
                params=params,
                timeout=self.timeout
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error setting servo angle: {e}")
            return False
    
    def deploy_pallet(self) -> bool:
        """Thò pallet ra (servo từ 0 -> 180 độ)"""
        logger.info("Deploying pallet...")
        return self.set_servo_angle(180)
    
    def retract_pallet(self) -> bool:
        """Rút pallet vào (servo từ 180 -> 0 độ)"""
        logger.info("Retracting pallet...")
        return self.set_servo_angle(0)
    
    # ===== LIFT SEQUENCE =====
    
    def move_to_floor_and_slot(self, floor: int, slot: int, 
                               floor_steps: Dict[int, int] = None,
                               slot_steps: Dict[Tuple[int, int], int] = None) -> bool:
        """
        Di chuyển lift đến tầng và vị trí cụ thể
        
        Args:
            floor: Tầng đích (2 hoặc 3)
            slot: Số slot (1-5)
            floor_steps: Dict ánh xạ tầng -> số bước
                {'2': 2000, '3': 4000}
            slot_steps: Dict ánh xạ (tầng, slot) -> vị trí X, Y
        """
        try:
            logger.info(f"Moving to floor {floor}, slot {slot}")
            
            # Mặc định (có thể calibrate lại)
            if floor_steps is None:
                floor_steps = {
                    1: 0,      # Tầng 1 (vị trí vào)
                    2: 2000,   # Tầng 2
                    3: 4000    # Tầng 3
                }
            
            if slot_steps is None:
                slot_steps = {}
                for f in [2, 3]:
                    for s in range(1, 6):
                        # Số bước X cho mỗi slot (giả định)
                        slot_steps[(f, s)] = s * 500
            
            # Bước 1: Di chuyển lên tầng (motor 1)
            vertical_pos = floor_steps.get(floor, 0)
            if not self.move_stepper_to(1, vertical_pos):
                return False
            
            time.sleep(2)  # Chờ hoàn thành
            
            # Bước 2: Di chuyển đến vị trí (motor 2)
            if floor in [2, 3]:
                horizontal_pos = slot_steps.get((floor, slot), slot * 500)
                if not self.move_stepper_to(2, horizontal_pos):
                    return False
                
                time.sleep(2)  # Chờ hoàn thành
            
            logger.info(f"Successfully moved to floor {floor}, slot {slot}")
            return True
        
        except Exception as e:
            logger.error(f"Error moving to floor and slot: {e}")
            return False
    
    def retrieve_vehicle(self, floor: int, slot: int) -> bool:
        """
        Quy trình lấy xe hoàn chỉnh:
        1. Di chuyển đến tầng/slot
        2. Thò pallet ra
        3. Chờ người dùng lấy xe
        4. Rút pallet vào
        
        Args:
            floor: Tầng
            slot: Vị trí slot
        """
        try:
            logger.info(f"Starting retrieval sequence: floor {floor}, slot {slot}")
            
            # Bước 1: Di chuyển đến vị trí
            if not self.move_to_floor_and_slot(floor, slot):
                logger.error("Failed to move to position")
                return False
            
            time.sleep(1)
            
            # Bước 2: Thò pallet ra
            if not self.deploy_pallet():
                logger.error("Failed to deploy pallet")
                return False
            
            logger.info("Pallet deployed. Waiting for user to take the vehicle...")
            time.sleep(5)  # Chờ người dùng lấy xe (có thể sử dụng sensor)
            
            # Bước 3: Rút pallet vào
            if not self.retract_pallet():
                logger.error("Failed to retract pallet")
                return False
            
            logger.info("Pallet retracted. Retrieval complete.")
            return True
        
        except Exception as e:
            logger.error(f"Error in retrieval sequence: {e}")
            return False
    
    def park_vehicle(self, floor: int, slot: int) -> bool:
        """
        Quy trình đỗ xe hoàn chỉnh:
        1. Di chuyển đến tầng/slot
        2. Rút pallet vào
        
        Args:
            floor: Tầng
            slot: Vị trí slot
        """
        try:
            logger.info(f"Starting parking sequence: floor {floor}, slot {slot}")
            
            # Bước 1: Di chuyển đến vị trí
            if not self.move_to_floor_and_slot(floor, slot):
                logger.error("Failed to move to position")
                return False
            
            time.sleep(1)
            
            # Bước 2: Rút pallet vào
            if not self.retract_pallet():
                logger.error("Failed to retract pallet")
                return False
            
            logger.info("Vehicle parked successfully.")
            return True
        
        except Exception as e:
            logger.error(f"Error in parking sequence: {e}")
            return False
    
    def get_status(self) -> Optional[Dict]:
        """Lấy trạng thái hiện tại của ESP32"""
        try:
            response = requests.get(
                f"{self.base_url}/status",
                timeout=self.timeout
            )
            if response.status_code == 200:
                return {
                    'status': response.text,
                    'is_connected': True
                }
            return None
        except Exception as e:
            logger.error(f"Error getting status: {e}")
            return None

class LiftManager:
    """Quản lý nhiều lift/tầng"""
    
    def __init__(self):
        self.lifts: Dict[int, LiftController] = {}
        self.floor_config = {}
    
    def add_lift(self, floor: int, ip_address: str, port: int = 80) -> bool:
        """Thêm lift cho một tầng"""
        try:
            self.lifts[floor] = LiftController(ip_address, port)
            return self.lifts[floor].is_connected
        except Exception as e:
            logger.error(f"Error adding lift for floor {floor}: {e}")
            return False
    
    def set_floor_config(self, floor: int, steps_to_floor: int, 
                         slot_positions: Dict[int, int]):
        """
        Cấu hình thông số cho tầng
        
        Args:
            floor: Số tầng
            steps_to_floor: Số bước để lên tầng này
            slot_positions: Dict slot -> vị trí X (bước)
        """
        self.floor_config[floor] = {
            'steps': steps_to_floor,
            'slots': slot_positions
        }
    
    def retrieve_vehicle(self, floor: int, slot: int) -> bool:
        """Lấy xe từ tầng và slot cụ thể"""
        if floor not in self.lifts:
            logger.error(f"No lift configured for floor {floor}")
            return False
        
        return self.lifts[floor].retrieve_vehicle(floor, slot)
    
    def park_vehicle(self, floor: int, slot: int) -> bool:
        """Đỗ xe tại tầng và slot cụ thể"""
        if floor not in self.lifts:
            logger.error(f"No lift configured for floor {floor}")
            return False
        
        return self.lifts[floor].park_vehicle(floor, slot)
    
    def get_lift_status(self, floor: int = None) -> Dict:
        """Lấy trạng thái lift"""
        if floor:
            if floor in self.lifts:
                return {'floor': floor, 'status': self.lifts[floor].get_status()}
            return {'floor': floor, 'status': 'Not found'}
        else:
            return {
                f: self.lifts[f].get_status()
                for f in self.lifts
            }
