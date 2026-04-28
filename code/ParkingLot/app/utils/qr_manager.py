import qrcode
import qrcode.image.svg
from pathlib import Path
import json
from typing import Dict, Optional
from datetime import datetime
import base64
from io import BytesIO
import logging

logger = logging.getLogger(__name__)

class QRCodeManager:
    """Quản lý tạo và quét mã QR"""
    
    def __init__(self, qr_storage_path: str = 'qrcodes'):
        """
        Khởi tạo QR manager
        
        Args:
            qr_storage_path: Đường dẫn lưu file QR
        """
        self.storage_path = Path(qr_storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def generate_vehicle_qr(self, vehicle_info: Dict, filename: str = None) -> Optional[str]:
        """
        Tạo QR code cho xe
        
        Args:
            vehicle_info: Thông tin xe {
                'vehicle_id': int,
                'license_plate': str,
                'floor': int,
                'slot_number': int,
                'check_in_time': str
            }
            filename: Tên file (nếu không, tự tạo từ biển số)
        
        Returns:
            Đường dẫn file QR code hoặc None
        """
        try:
            # Chuẩn bị dữ liệu QR
            qr_data = {
                'vehicle_id': vehicle_info.get('vehicle_id'),
                'license_plate': vehicle_info.get('license_plate'),
                'floor': vehicle_info.get('floor'),
                'slot_number': vehicle_info.get('slot_number'),
                'check_in_time': vehicle_info.get('check_in_time'),
                'generated_at': datetime.now().isoformat()
            }
            
            qr_json = json.dumps(qr_data, ensure_ascii=False)
            
            # Tạo QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(qr_json)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Lưu file
            if not filename:
                plate = vehicle_info.get('license_plate', 'unknown').replace(' ', '_')
                filename = f"{plate}_{int(datetime.now().timestamp())}.png"
            
            filepath = self.storage_path / filename
            img.save(str(filepath))
            
            logger.info(f"Generated QR code: {filepath}")
            return str(filepath)
        
        except Exception as e:
            logger.error(f"Error generating QR code: {e}")
            return None
    
    def generate_retrieval_url(self, vehicle_id: int, server_url: str = "http://localhost:5000") -> str:
        """
        Tạo URL quét QR để lấy xe
        
        Args:
            vehicle_id: ID xe
            server_url: URL của server
        
        Returns:
            URL đầy đủ
        """
        return f"{server_url}/retrieve/{vehicle_id}"
    
    def decode_qr_data(self, qr_json_str: str) -> Optional[Dict]:
        """
        Giải mã dữ liệu QR
        
        Args:
            qr_json_str: Chuỗi JSON từ QR code
        
        Returns:
            Dict dữ liệu hoặc None
        """
        try:
            return json.loads(qr_json_str)
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding QR: {e}")
            return None
    
    def get_qr_base64(self, vehicle_info: Dict) -> Optional[str]:
        """
        Tạo QR code và trả về base64 (để hiển thị trực tiếp)
        
        Args:
            vehicle_info: Thông tin xe
        
        Returns:
            Base64 string của QR code
        """
        try:
            qr_data = {
                'vehicle_id': vehicle_info.get('vehicle_id'),
                'license_plate': vehicle_info.get('license_plate'),
                'floor': vehicle_info.get('floor'),
                'slot_number': vehicle_info.get('slot_number'),
                'check_in_time': vehicle_info.get('check_in_time'),
            }
            
            qr_json = json.dumps(qr_data, ensure_ascii=False)
            
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(qr_json)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Convert to base64
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            buffer.seek(0)
            img_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            return f"data:image/png;base64,{img_base64}"
        
        except Exception as e:
            logger.error(f"Error generating QR base64: {e}")
            return None
    
    def create_retrieval_page(self, vehicle_info: Dict, server_url: str) -> str:
        """
        Tạo trang HTML để hiển thị khi quét QR
        
        Args:
            vehicle_info: Thông tin xe
            server_url: URL server
        
        Returns:
            HTML string
        """
        qr_base64 = self.get_qr_base64(vehicle_info)
        plate = vehicle_info.get('license_plate', 'Unknown')
        floor = vehicle_info.get('floor', '?')
        slot = vehicle_info.get('slot_number', '?')
        vehicle_id = vehicle_info.get('vehicle_id')
        
        html = f"""
        <!DOCTYPE html>
        <html lang="vi">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Lấy Xe - Bãi Đỗ</title>
            <style>
                * {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }}
                
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    padding: 20px;
                }}
                
                .container {{
                    background: white;
                    border-radius: 20px;
                    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
                    padding: 40px;
                    max-width: 500px;
                    text-align: center;
                }}
                
                .header {{
                    margin-bottom: 30px;
                }}
                
                .header h1 {{
                    color: #333;
                    font-size: 28px;
                    margin-bottom: 10px;
                }}
                
                .header p {{
                    color: #666;
                    font-size: 16px;
                }}
                
                .qr-display {{
                    margin: 30px 0;
                    padding: 20px;
                    background: #f5f5f5;
                    border-radius: 15px;
                }}
                
                .qr-display img {{
                    max-width: 300px;
                    height: auto;
                }}
                
                .vehicle-info {{
                    background: #f9f9f9;
                    padding: 20px;
                    border-radius: 15px;
                    margin: 25px 0;
                    text-align: left;
                }}
                
                .info-row {{
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 12px;
                    font-size: 16px;
                }}
                
                .info-label {{
                    color: #666;
                    font-weight: 600;
                }}
                
                .info-value {{
                    color: #333;
                    font-weight: bold;
                }}
                
                .action-buttons {{
                    display: flex;
                    gap: 10px;
                    margin-top: 30px;
                }}
                
                .btn {{
                    flex: 1;
                    padding: 15px;
                    border: none;
                    border-radius: 10px;
                    font-size: 16px;
                    font-weight: 600;
                    cursor: pointer;
                    transition: all 0.3s ease;
                }}
                
                .btn-primary {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                }}
                
                .btn-primary:hover {{
                    transform: translateY(-2px);
                    box-shadow: 0 10px 20px rgba(102, 126, 234, 0.4);
                }}
                
                .btn-secondary {{
                    background: #f0f0f0;
                    color: #333;
                }}
                
                .btn-secondary:hover {{
                    background: #e0e0e0;
                }}
                
                .status {{
                    margin-top: 20px;
                    padding: 15px;
                    border-radius: 10px;
                    font-size: 14px;
                }}
                
                .status.processing {{
                    background: #fff3cd;
                    color: #856404;
                }}
                
                .status.success {{
                    background: #d4edda;
                    color: #155724;
                }}
                
                .spinner {{
                    display: inline-block;
                    width: 20px;
                    height: 20px;
                    border: 3px solid #f3f3f3;
                    border-top: 3px solid #667eea;
                    border-radius: 50%;
                    animation: spin 1s linear infinite;
                    margin-right: 10px;
                }}
                
                @keyframes spin {{
                    0% {{ transform: rotate(0deg); }}
                    100% {{ transform: rotate(360deg); }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🚗 Lấy Xe Của Bạn</h1>
                    <p>Hệ thống bãi đỗ xe thông minh</p>
                </div>
                
                <div class="qr-display">
                    <p style="color: #666; margin-bottom: 15px;">Mã QR của bạn</p>
                    <img src="{qr_base64}" alt="QR Code">
                </div>
                
                <div class="vehicle-info">
                    <div class="info-row">
                        <span class="info-label">Biển số xe:</span>
                        <span class="info-value">{plate}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Tầng:</span>
                        <span class="info-value">{floor}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Vị trí:</span>
                        <span class="info-value">Slot {slot}</span>
                    </div>
                </div>
                
                <div class="action-buttons">
                    <button class="btn btn-primary" onclick="retrieveVehicle()">
                        Lấy Xe Ngay
                    </button>
                    <button class="btn btn-secondary" onclick="goBack()">
                        Quay Lại
                    </button>
                </div>
                
                <div class="status" id="status" style="display:none;"></div>
            </div>
            
            <script>
                async function retrieveVehicle() {{
                    const btn = event.target;
                    const statusDiv = document.getElementById('status');
                    
                    btn.disabled = true;
                    statusDiv.style.display = 'block';
                    statusDiv.className = 'status processing';
                    statusDiv.innerHTML = '<span class="spinner"></span> Đang nâng xe...';
                    
                    try {{
                        const response = await fetch('{server_url}/api/retrieve', {{
                            method: 'POST',
                            headers: {{'Content-Type': 'application/json'}},
                            body: JSON.stringify({{ vehicle_id: {vehicle_id} }})
                        }});
                        
                        const data = await response.json();
                        
                        if (response.ok) {{
                            statusDiv.className = 'status success';
                            statusDiv.innerHTML = '✅ Xe của bạn sẵn sàng! Vui lòng quay lại bãi đỗ để lấy xe.';
                        }} else {{
                            statusDiv.className = 'status';
                            statusDiv.style.background = '#f8d7da';
                            statusDiv.style.color = '#721c24';
                            statusDiv.innerHTML = '❌ ' + (data.error || 'Có lỗi xảy ra');
                        }}
                    }} catch (error) {{
                        statusDiv.className = 'status';
                        statusDiv.style.background = '#f8d7da';
                        statusDiv.style.color = '#721c24';
                        statusDiv.innerHTML = '❌ Lỗi kết nối: ' + error.message;
                    }}
                    
                    btn.disabled = false;
                }}
                
                function goBack() {{
                    window.history.back();
                }}
            </script>
        </body>
        </html>
        """
        
        return html
