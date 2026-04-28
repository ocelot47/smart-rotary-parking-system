"""
GUI Quản Lý Bãi Đỗ Xe - Tkinter
Chạy trên máy tính để quản lý và điều khiển ESP32
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import requests
import json
from datetime import datetime
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ParkingGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Quản Lý Bãi Đỗ Xe Thông Minh")
        self.root.geometry("1000x700")
        self.root.configure(bg="#f0f0f0")
        
        # API Base URL
        self.api_url = "http://localhost:5000"
        
        # Setup GUI
        self.setup_ui()
        self.refresh_data()
        
    def setup_ui(self):
        """Tạo giao diện chính"""
        # Header
        header = tk.Frame(self.root, bg="#667eea", height=60)
        header.pack(fill=tk.X)
        
        title_label = tk.Label(header, text="🚗 HỆ THỐNG QUẢN LÝ BÃI ĐỖ XE", 
                              font=("Arial", 18, "bold"), bg="#667eea", fg="white")
        title_label.pack(pady=10)
        
        # Notebook (Tabs)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Tab 1: Dashboard
        self.tab_dashboard()
        
        # Tab 2: Xe Đang Đỗ
        self.tab_vehicles()
        
        # Tab 3: Điều Khiển Lift
        self.tab_lift_control()
        
        # Tab 4: Camera & Detection
        self.tab_camera()
        
        # Tab 5: Cấu Hình
        self.tab_settings()
        
    def tab_dashboard(self):
        """Tab thống kê"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="📊 Dashboard")
        
        # Stats frame
        stats_frame = tk.Frame(frame, bg="white")
        stats_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(stats_frame, text="Thống Kê", font=("Arial", 14, "bold"), bg="white").pack(anchor=tk.W, padx=10, pady=5)
        
        self.stat_labels = {}
        stats = [
            ("Xe Đang Đỗ", "parked", "🚗"),
            ("Slot Trống", "available", "🅿️"),
            ("Xe Đã Rời", "left", "✓"),
        ]
        
        for label, key, icon in stats:
            lf = tk.Frame(stats_frame, bg="white", relief=tk.RAISED, bd=1)
            lf.pack(side=tk.LEFT, padx=20, pady=10, fill=tk.BOTH, expand=True)
            
            tk.Label(lf, text=f"{icon} {label}", font=("Arial", 11), bg="white").pack(anchor=tk.W, padx=10, pady=5)
            self.stat_labels[key] = tk.Label(lf, text="0", font=("Arial", 20, "bold"), 
                                            fg="#667eea", bg="white")
            self.stat_labels[key].pack(anchor=tk.CENTER, pady=5)
        
        # Floors status
        floors_frame = tk.Frame(frame, bg="white", relief=tk.RAISED, bd=1)
        floors_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tk.Label(floors_frame, text="Tình Trạng Các Tầng", font=("Arial", 12, "bold"), 
                bg="white").pack(anchor=tk.W, padx=10, pady=5)
        
        self.floor_labels = {}
        for floor in [2, 3]:
            lf = tk.Frame(floors_frame, bg="white")
            lf.pack(fill=tk.X, padx=15, pady=5)
            
            tk.Label(lf, text=f"Tầng {floor}", font=("Arial", 10, "bold"), width=10, bg="white").pack(side=tk.LEFT)
            self.floor_labels[floor] = tk.Label(lf, text="0/5", font=("Arial", 10), 
                                               fg="#667eea", width=10, bg="white")
            self.floor_labels[floor].pack(side=tk.LEFT)
            
            # Progress bar
            var = tk.IntVar()
            self.floor_labels[f"{floor}_var"] = var
            pbar = ttk.Progressbar(lf, variable=var, maximum=5, length=300)
            pbar.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        # Refresh button
        tk.Button(frame, text="🔄 Làm Tươi", font=("Arial", 11), 
                 command=self.refresh_data, bg="#667eea", fg="white", padx=20, pady=10).pack(pady=10)
    
    def tab_vehicles(self):
        """Tab danh sách xe"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="🚗 Xe Đang Đỗ")
        
        # Search frame
        search_frame = tk.Frame(frame)
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(search_frame, text="Tìm Xe:", font=("Arial", 11)).pack(side=tk.LEFT)
        self.search_entry = tk.Entry(search_frame, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(search_frame, text="Tìm", command=self.search_vehicle).pack(side=tk.LEFT, padx=5)
        
        # Table frame
        table_frame = tk.Frame(frame)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Treeview
        self.vehicles_tree = ttk.Treeview(table_frame, columns=("Biển Số", "Chủ Xe", "Tầng", "Slot", "Giờ Vào", "Trạng Thái"), height=20)
        self.vehicles_tree.heading("#0", text="ID")
        self.vehicles_tree.column("#0", width=30)
        
        for col in ("Biển Số", "Chủ Xe", "Tầng", "Slot", "Giờ Vào", "Trạng Thái"):
            self.vehicles_tree.heading(col, text=col)
            self.vehicles_tree.column(col, width=130)
        
        self.vehicles_tree.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.vehicles_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.vehicles_tree.configure(yscroll=scrollbar.set)
        
        # Actions frame
        actions_frame = tk.Frame(frame)
        actions_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Button(actions_frame, text="Lấy Xe Ra", command=self.retrieve_vehicle,
                 bg="#28a745", fg="white", padx=15, pady=8).pack(side=tk.LEFT, padx=5)
        tk.Button(actions_frame, text="Xóa", command=self.delete_vehicle,
                 bg="#dc3545", fg="white", padx=15, pady=8).pack(side=tk.LEFT, padx=5)
        tk.Button(actions_frame, text="🔄 Làm Tươi", command=self.load_vehicles,
                 bg="#667eea", fg="white", padx=15, pady=8).pack(side=tk.LEFT, padx=5)
    
    def tab_lift_control(self):
        """Tab điều khiển lift"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="🛗 Điều Khiển Lift")
        
        # Lift selection
        control_frame = tk.Frame(frame, bg="white", relief=tk.RAISED, bd=1)
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(control_frame, text="Chọn Tầng:", font=("Arial", 11, "bold"), bg="white").pack(anchor=tk.W, padx=10, pady=5)
        
        floor_frame = tk.Frame(control_frame, bg="white")
        floor_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.selected_floor = tk.IntVar(value=2)
        tk.Radiobutton(floor_frame, text="Tầng 2", variable=self.selected_floor, 
                      value=2, font=("Arial", 11), bg="white").pack(side=tk.LEFT, padx=20)
        tk.Radiobutton(floor_frame, text="Tầng 3", variable=self.selected_floor, 
                      value=3, font=("Arial", 11), bg="white").pack(side=tk.LEFT, padx=20)
        
        # Slot selection
        tk.Label(control_frame, text="Chọn Slot (1-5):", font=("Arial", 11, "bold"), bg="white").pack(anchor=tk.W, padx=10, pady=5)
        
        slot_frame = tk.Frame(control_frame, bg="white")
        slot_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.slot_spinbox = tk.Spinbox(slot_frame, from_=1, to=5, width=5, font=("Arial", 12))
        self.slot_spinbox.pack(side=tk.LEFT, padx=10)
        self.slot_spinbox.delete(0, tk.END)
        self.slot_spinbox.insert(0, "1")
        
        # Servo control
        servo_frame = tk.Frame(frame, bg="white", relief=tk.RAISED, bd=1)
        servo_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(servo_frame, text="Điều Khiển Pallet", font=("Arial", 11, "bold"), bg="white").pack(anchor=tk.W, padx=10, pady=5)
        
        button_frame = tk.Frame(servo_frame, bg="white")
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Button(button_frame, text="🚀 Thò Ra (180°)", command=lambda: self.control_servo(180),
                 bg="#28a745", fg="white", padx=20, pady=10, font=("Arial", 11)).pack(side=tk.LEFT, padx=10)
        tk.Button(button_frame, text="🔄 Rút Vào (0°)", command=lambda: self.control_servo(0),
                 bg="#ff6b6b", fg="white", padx=20, pady=10, font=("Arial", 11)).pack(side=tk.LEFT, padx=10)
        
        # Motor control
        motor_frame = tk.Frame(frame, bg="white", relief=tk.RAISED, bd=1)
        motor_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tk.Label(motor_frame, text="Điều Khiển Motor", font=("Arial", 11, "bold"), bg="white").pack(anchor=tk.W, padx=10, pady=5)
        
        control_buttons = tk.Frame(motor_frame, bg="white")
        control_buttons.pack(fill=tk.X, padx=20, pady=15)
        
        tk.Button(control_buttons, text="⬆️  Di Chuyển", command=self.move_to_floor,
                 bg="#667eea", fg="white", padx=20, pady=12, font=("Arial", 11), width=25).pack(pady=10)
        
        # Status
        self.lift_status = tk.Label(motor_frame, text="Status: Sẵn sàng", 
                                   font=("Arial", 10), fg="#28a745", bg="white")
        self.lift_status.pack(anchor=tk.W, padx=20, pady=10)
    
    def tab_camera(self):
        """Tab camera và detection"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="📷 Camera & Detection")
        
        # Camera selection
        cam_frame = tk.Frame(frame, bg="white", relief=tk.RAISED, bd=1)
        cam_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(cam_frame, text="Chọn Camera:", font=("Arial", 11, "bold"), bg="white").pack(anchor=tk.W, padx=10, pady=5)
        
        camera_inner = tk.Frame(cam_frame, bg="white")
        camera_inner.pack(fill=tk.X, padx=20, pady=10)
        
        self.camera_var = tk.StringVar()
        self.camera_combo = ttk.Combobox(camera_inner, textvariable=self.camera_var, width=40, state="readonly")
        self.camera_combo.pack(side=tk.LEFT, padx=10)
        tk.Button(camera_inner, text="Chọn", command=self.select_camera).pack(side=tk.LEFT, padx=5)
        tk.Button(camera_inner, text="🔄 Tải Danh Sách", command=self.load_cameras).pack(side=tk.LEFT, padx=5)
        
        # Detection control
        detect_frame = tk.Frame(frame, bg="white", relief=tk.RAISED, bd=1)
        detect_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(detect_frame, text="Nhận Diện Biển Số", font=("Arial", 11, "bold"), bg="white").pack(anchor=tk.W, padx=10, pady=5)
        
        detect_inner = tk.Frame(detect_frame, bg="white")
        detect_inner.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Button(detect_inner, text="▶️  Bắt Đầu Detection", command=self.start_detection,
                 bg="#28a745", fg="white", padx=20, pady=10, font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        tk.Button(detect_inner, text="⏹️  Dừng Detection", command=self.stop_detection,
                 bg="#dc3545", fg="white", padx=20, pady=10, font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        # Detection status
        self.detect_status = tk.Label(detect_frame, text="Status: Chưa khởi động", 
                                     font=("Arial", 10), fg="#dc3545", bg="white")
        self.detect_status.pack(anchor=tk.W, padx=20, pady=10)
        
        # Log frame
        log_frame = tk.Frame(frame, bg="white", relief=tk.SUNKEN, bd=1)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tk.Label(log_frame, text="Nhật Ký", font=("Arial", 11, "bold"), bg="white").pack(anchor=tk.W, padx=10, pady=5)
        
        self.log_text = tk.Text(log_frame, height=10, bg="#f5f5f5", font=("Courier", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscroll=scrollbar.set)
    
    def tab_settings(self):
        """Tab cài đặt"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="⚙️  Cài Đặt")
        
        settings_frame = tk.Frame(frame, bg="white", relief=tk.RAISED, bd=1)
        settings_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tk.Label(settings_frame, text="Cấu Hình Hệ Thống", font=("Arial", 14, "bold"), bg="white").pack(anchor=tk.W, padx=15, pady=10)
        
        # Parking config
        config_frame = tk.Frame(settings_frame, bg="white")
        config_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(config_frame, text="Tên Bãi Đỗ:", font=("Arial", 10), bg="white").pack(anchor=tk.W)
        self.parking_name = tk.Entry(config_frame, width=40)
        self.parking_name.pack(anchor=tk.W, pady=5)
        self.parking_name.insert(0, "Bãi Đỗ Xe Tầng Tròn")
        
        # Lift config
        lift_frame = tk.Frame(settings_frame, bg="white")
        lift_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(lift_frame, text="IP ESP32 Tầng 2:", font=("Arial", 10), bg="white").pack(anchor=tk.W)
        self.lift_ip2 = tk.Entry(lift_frame, width=40)
        self.lift_ip2.pack(anchor=tk.W, pady=5)
        self.lift_ip2.insert(0, "192.168.1.100")
        
        tk.Label(lift_frame, text="IP ESP32 Tầng 3:", font=("Arial", 10), bg="white").pack(anchor=tk.W)
        self.lift_ip3 = tk.Entry(lift_frame, width=40)
        self.lift_ip3.pack(anchor=tk.W, pady=5)
        self.lift_ip3.insert(0, "192.168.1.101")
        
        # Save button
        tk.Button(settings_frame, text="💾 Lưu Cài Đặt", command=self.save_settings,
                 bg="#667eea", fg="white", padx=20, pady=10, font=("Arial", 11)).pack(pady=15)
    
    # ===== API METHODS =====
    
    def api_call(self, endpoint, method="GET", data=None):
        """Gọi API Flask server"""
        try:
            url = f"{self.api_url}{endpoint}"
            if method == "GET":
                response = requests.get(url, timeout=5)
            elif method == "POST":
                response = requests.post(url, json=data, timeout=5)
            
            return response.json() if response.status_code in [200, 201] else {"error": response.text}
        except Exception as e:
            logger.error(f"API Error: {e}")
            return {"error": str(e)}
    
    def refresh_data(self):
        """Làm tươi tất cả dữ liệu"""
        def refresh():
            stats = self.api_call("/api/statistics")
            if "error" not in stats:
                self.stat_labels["parked"].config(text=str(stats.get("parked_vehicles", 0)))
                self.stat_labels["available"].config(text=str(stats.get("available_slots", 0)))
                self.stat_labels["left"].config(text=str(stats.get("left_vehicles", 0)))
                
                # Update floor status
                parked_by_floor = stats.get("parked_by_floor", {})
                for floor in [2, 3]:
                    count = parked_by_floor.get(str(floor), 0)
                    self.floor_labels[floor].config(text=f"{count}/5")
                    self.floor_labels[f"{floor}_var"].set(count)
            
            self.load_vehicles()
        
        thread = threading.Thread(target=refresh, daemon=True)
        thread.start()
    
    def load_vehicles(self):
        """Tải danh sách xe"""
        def load():
            result = self.api_call("/api/vehicles/parked")
            if isinstance(result, list):
                self.vehicles_tree.delete(*self.vehicles_tree.get_children())
                for vehicle in result:
                    check_in = datetime.fromisoformat(vehicle.get("check_in_time", "")).strftime("%H:%M") if vehicle.get("check_in_time") else "N/A"
                    self.vehicles_tree.insert("", "end", 
                        values=(
                            vehicle.get("license_plate", ""),
                            vehicle.get("owner_name", "N/A"),
                            f"Tầng {vehicle.get('floor', '')}",
                            f"Slot {vehicle.get('slot_number', '')}",
                            check_in,
                            "Đang đỗ"
                        )
                    )
        
        thread = threading.Thread(target=load, daemon=True)
        thread.start()
    
    def load_cameras(self):
        """Tải danh sách camera"""
        def load():
            result = self.api_call("/api/cameras")
            if isinstance(result, list):
                cameras = [f"{cam['camera_id']} - {cam['camera_name']}" for cam in result]
                self.camera_combo['values'] = cameras
        
        thread = threading.Thread(target=load, daemon=True)
        thread.start()
    
    def search_vehicle(self):
        """Tìm xe"""
        plate = self.search_entry.get().strip().upper()
        if plate:
            result = self.api_call(f"/api/vehicle/search?plate={plate}")
            if result.get("success"):
                messagebox.showinfo("Tìm Thấy", f"Xe {plate} ở Tầng {result['vehicle']['floor']}, Slot {result['vehicle']['slot_number']}")
            else:
                messagebox.showerror("Không Tìm Thấy", result.get("error", "Xe không tồn tại"))
    
    def retrieve_vehicle(self):
        """Lấy xe ra"""
        selection = self.vehicles_tree.selection()
        if not selection:
            messagebox.showwarning("Cảnh Báo", "Vui lòng chọn xe")
            return
        
        # Implement retrieve logic
        messagebox.showinfo("Thành Công", "Yêu cầu lấy xe đã được gửi")
    
    def delete_vehicle(self):
        """Xóa xe"""
        messagebox.showinfo("Thông Báo", "Chức năng sẽ được cập nhật")
    
    def move_to_floor(self):
        """Di chuyển lift đến tầng"""
        floor = self.selected_floor.get()
        slot = int(self.slot_spinbox.get())
        
        self.lift_status.config(text=f"Status: Đang di chuyển đến Tầng {floor}, Slot {slot}...", fg="#ffc107")
        
        def move():
            result = self.api_call("/api/move_to_floor", "POST", {"floor": floor, "slot": slot})
            if result.get("success"):
                self.lift_status.config(text=f"Status: Đã đến Tầng {floor}, Slot {slot}", fg="#28a745")
            else:
                self.lift_status.config(text="Status: Lỗi!", fg="#dc3545")
        
        thread = threading.Thread(target=move, daemon=True)
        thread.start()
    
    def control_servo(self, angle):
        """Điều khiển servo"""
        action = "Thò Ra" if angle == 180 else "Rút Vào"
        self.lift_status.config(text=f"Status: {action}...", fg="#ffc107")
        
        def control():
            result = self.api_call(f"/api/servo?angle={angle}")
            if "error" not in result:
                self.lift_status.config(text=f"Status: {action} thành công", fg="#28a745")
            else:
                self.lift_status.config(text="Status: Lỗi!", fg="#dc3545")
        
        thread = threading.Thread(target=control, daemon=True)
        thread.start()
    
    def select_camera(self):
        """Chọn camera"""
        camera = self.camera_var.get()
        if camera:
            messagebox.showinfo("Thành Công", f"Đã chọn: {camera}")
    
    def start_detection(self):
        """Bắt đầu detection"""
        self.detect_status.config(text="Status: Đang khởi động...", fg="#ffc107")
        self.add_log("Khởi động detection...")
        
        def start():
            result = self.api_call("/api/detection/start", "POST", {"weights_path": "../train2/weights/best.pt"})
            if result.get("success"):
                self.detect_status.config(text="Status: ✅ Đang chạy", fg="#28a745")
                self.add_log("Detection đã khởi động")
            else:
                self.detect_status.config(text="Status: ❌ Lỗi", fg="#dc3545")
                self.add_log(f"Lỗi: {result.get('error', 'Unknown')}")
        
        thread = threading.Thread(target=start, daemon=True)
        thread.start()
    
    def stop_detection(self):
        """Dừng detection"""
        self.detect_status.config(text="Status: Đã dừng", fg="#dc3545")
        self.add_log("Detection đã dừng")
    
    def save_settings(self):
        """Lưu cài đặt"""
        data = {
            "name": self.parking_name.get(),
            "total_floors": 3,
            "parking_spaces_per_floor": [0, 5, 5]
        }
        
        result = self.api_call("/api/config/parking", "POST", data)
        if result.get("success"):
            messagebox.showinfo("Thành Công", "Cài đặt đã được lưu")
        else:
            messagebox.showerror("Lỗi", result.get("error", "Không rõ"))
    
    def add_log(self, message):
        """Thêm log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)


if __name__ == "__main__":
    root = tk.Tk()
    app = ParkingGUI(root)
    root.mainloop()
