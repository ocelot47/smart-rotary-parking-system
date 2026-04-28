import cv2
import numpy as np
from ultralytics import YOLO
import threading
from typing import Tuple, Dict, List, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class PlateDetector:
    """Nhận diện biển số xe sử dụng YOLOv8"""
    
    def __init__(self, weights_path: str):
        """
        Khởi tạo detector
        
        Args:
            weights_path: Đường dẫn đến file weights (.pt)
        """
        try:
            self.model = YOLO(weights_path)
            logger.info(f"Loaded YOLOv8 model from {weights_path}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise
        
        self.is_detecting = False
        self.current_frame = None
        self.latest_detections = []
        self.lock = threading.Lock()
    
    def detect_from_image(self, image_path: str) -> List[Dict]:
        """
        Nhận diện biển số từ ảnh file
        
        Args:
            image_path: Đường dẫn đến tệp ảnh
        
        Returns:
            Danh sách các biển số phát hiện được
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                logger.error(f"Cannot read image: {image_path}")
                return []
            
            return self.detect_from_frame(img)
        except Exception as e:
            logger.error(f"Detection error: {e}")
            return []
    
    def detect_from_frame(self, frame: np.ndarray) -> List[Dict]:
        """
        Nhận diện biển số từ frame video/camera
        
        Args:
            frame: Frame từ video stream (numpy array)
        
        Returns:
            Danh sách các biển số phát hiện được
        """
        detections = []
        
        try:
            results = self.model(frame, verbose=False)
            
            for result in results:
                for box in result.boxes:
                    confidence = float(box.conf[0])
                    
                    # Lấy tọa độ bounding box
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    
                    # Crop vùng chứa biển số
                    plate_region = frame[y1:y2, x1:x2]
                    
                    detection = {
                        'bbox': {
                            'x1': x1,
                            'y1': y1,
                            'x2': x2,
                            'y2': y2,
                            'width': x2 - x1,
                            'height': y2 - y1
                        },
                        'confidence': confidence,
                        'plate_region': plate_region.copy()  # Crop của biển số
                    }
                    
                    detections.append(detection)
        
        except Exception as e:
            logger.error(f"Detection error: {e}")
        
        return detections
    
    def detect_with_ocr(self, frame: np.ndarray) -> List[Dict]:
        """
        Nhận diện và trích xuất text từ biển số (cần module OCR)
        
        Args:
            frame: Frame từ video stream
        
        Returns:
            Danh sách biển số với text trích xuất
        """
        detections = self.detect_from_frame(frame)
        
        for detection in detections:
            try:
                plate_img = detection['plate_region']
                # Chuẩn hóa ảnh cho OCR
                gray = cv2.cvtColor(plate_img, cv2.COLOR_BGR2GRAY)
                # Có thể thêm preprocessing (threshold, morphology, etc.)
                
                detection['plate_image'] = gray
                # Text OCR sẽ được xử lý ở module riêng
                
            except Exception as e:
                logger.error(f"OCR preprocessing error: {e}")
        
        return detections
    
    def draw_detections(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """
        Vẽ bounding box lên frame
        
        Args:
            frame: Frame gốc
            detections: Danh sách detections
        
        Returns:
            Frame sau khi vẽ
        """
        frame_copy = frame.copy()
        
        for detection in detections:
            bbox = detection['bbox']
            confidence = detection['confidence']
            
            x1, y1, x2, y2 = bbox['x1'], bbox['y1'], bbox['x2'], bbox['y2']
            
            # Vẽ bounding box
            cv2.rectangle(frame_copy, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Vẽ confidence
            text = f"Plate: {confidence:.2f}"
            cv2.putText(frame_copy, text, (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        return frame_copy

class CameraManager:
    """Quản lý kết nối camera"""
    
    def __init__(self):
        self.cameras = {}
        self.active_camera = None
        self.frame_buffer = None
        self.is_streaming = False
        self.lock = threading.Lock()
    
    def add_camera(self, camera_id: str, source: str, name: str = None):
        """
        Thêm camera
        
        Args:
            camera_id: ID duy nhất của camera
            source: Source (đường dẫn file, URL stream, hoặc index camera)
            name: Tên camera
        """
        try:
            cap = cv2.VideoCapture(source)
            if not cap.isOpened():
                logger.error(f"Cannot open camera: {source}")
                return False
            
            self.cameras[camera_id] = {
                'capture': cap,
                'source': source,
                'name': name or camera_id,
                'is_active': False
            }
            logger.info(f"Added camera: {camera_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error adding camera: {e}")
            return False
    
    def list_cameras(self) -> List[Dict]:
        """Liệt kê danh sách camera"""
        return [
            {
                'id': cid,
                'name': cam['name'],
                'source': cam['source'],
                'is_active': cam['is_active']
            }
            for cid, cam in self.cameras.items()
        ]
    
    def select_camera(self, camera_id: str) -> bool:
        """Chọn camera hoạt động"""
        if camera_id not in self.cameras:
            logger.error(f"Camera not found: {camera_id}")
            return False
        
        with self.lock:
            if self.active_camera and self.active_camera != camera_id:
                self.cameras[self.active_camera]['is_active'] = False
            
            self.active_camera = camera_id
            self.cameras[camera_id]['is_active'] = True
            logger.info(f"Selected camera: {camera_id}")
        
        return True
    
    def get_frame(self) -> Optional[np.ndarray]:
        """Lấy frame từ camera hiện tại"""
        if not self.active_camera:
            return None
        
        try:
            cap = self.cameras[self.active_camera]['capture']
            ret, frame = cap.read()
            
            if ret:
                with self.lock:
                    self.frame_buffer = frame.copy()
                return frame
            else:
                logger.warning(f"Failed to read frame from {self.active_camera}")
                return None
        
        except Exception as e:
            logger.error(f"Error getting frame: {e}")
            return None
    
    def release_camera(self, camera_id: str = None):
        """Giải phóng camera"""
        if camera_id:
            if camera_id in self.cameras:
                self.cameras[camera_id]['capture'].release()
                del self.cameras[camera_id]
        else:
            for cam in self.cameras.values():
                cam['capture'].release()
            self.cameras.clear()

class DetectionPipeline:
    """Pipeline tích hợp nhận diện"""
    
    def __init__(self, weights_path: str):
        self.detector = PlateDetector(weights_path)
        self.camera_manager = CameraManager()
        self.last_detections = []
        self.detection_thread = None
        self.is_running = False
    
    def initialize_cameras(self, cameras_config: List[Dict]) -> bool:
        """
        Khởi tạo camera từ config
        
        Args:
            cameras_config: Danh sách config camera
                [{
                    'id': 'camera_0',
                    'source': 0,  # hoặc URL
                    'name': 'Camera 1'
                }, ...]
        """
        for cam_cfg in cameras_config:
            self.camera_manager.add_camera(
                cam_cfg['id'],
                cam_cfg['source'],
                cam_cfg.get('name')
            )
        
        return len(self.camera_manager.cameras) > 0
    
    def detect_single_frame(self, frame: np.ndarray) -> List[Dict]:
        """Nhận diện từ một frame"""
        return self.detector.detect_from_frame(frame)
    
    def detect_from_selected_camera(self) -> List[Dict]:
        """Nhận diện từ camera đang chọn"""
        frame = self.camera_manager.get_frame()
        if frame is None:
            return []
        
        return self.detect_from_frame(frame)
    
    def get_status(self) -> Dict:
        """Lấy trạng thái pipeline"""
        return {
            'cameras': self.camera_manager.list_cameras(),
            'active_camera': self.camera_manager.active_camera,
            'last_detections_count': len(self.last_detections),
            'is_running': self.is_running
        }
