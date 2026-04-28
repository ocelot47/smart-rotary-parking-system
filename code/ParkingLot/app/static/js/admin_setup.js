// ===== Admin Setup JS =====

async function apiCall(url, method = 'GET', data = null) {
    const options = {
        method: method,
        headers: {
            'Content-Type': 'application/json'
        }
    };

    if (data) {
        options.body = JSON.stringify(data);
    }

    try {
        const response = await fetch(url, options);
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        return null;
    }
}

function showAlert(message, type = 'success') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.textContent = message;
    
    document.body.insertBefore(alertDiv, document.body.firstChild);
    
    setTimeout(() => {
        alertDiv.remove();
    }, 3000);
}

// ===== TAB SWITCHING =====

function switchTab(tabName) {
    // Hide all tabs
    const tabs = document.querySelectorAll('.tab-content');
    tabs.forEach(tab => tab.classList.remove('active'));
    
    // Remove active from buttons
    const buttons = document.querySelectorAll('.tab-button');
    buttons.forEach(btn => btn.classList.remove('active'));
    
    // Show selected tab
    document.getElementById(tabName).classList.add('active');
    
    // Set active button
    event.target.classList.add('active');
}

// ===== TAB 1: GENERAL CONFIG =====

document.getElementById('generalConfigForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const totalFloors = document.getElementById('totalFloors').value;
    const slotsStr = document.getElementById('slotsPerFloor').value;
    const parking_spaces_per_floor = slotsStr.split(',').map(s => parseInt(s.trim()));
    
    const data = {
        name: document.getElementById('parkingName').value,
        total_floors: parseInt(totalFloors),
        parking_spaces_per_floor: parking_spaces_per_floor
    };
    
    const result = await apiCall('/api/config/parking', 'POST', data);
    
    if (result && result.success) {
        showAlert(result.message, 'success');
    }
});

// ===== TAB 2: CAMERAS =====

document.getElementById('cameraForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const data = {
        camera_id: document.getElementById('cameraId').value,
        camera_name: document.getElementById('cameraName').value,
        location: document.getElementById('cameraLocation').value,
        camera_type: document.getElementById('cameraType').value,
        stream_url: document.getElementById('streamUrl').value
    };
    
    const result = await apiCall('/api/cameras', 'POST', data);
    
    if (result && result.success) {
        showAlert(result.message, 'success');
        document.getElementById('cameraForm').reset();
        loadCamerasList();
    }
});

async function loadCamerasList() {
    const result = await apiCall('/api/cameras');
    
    if (result) {
        const list = document.getElementById('camerasList');
        if (list) {
            list.innerHTML = '';
            
            result.forEach(camera => {
                const div = document.createElement('div');
                div.style.cssText = 'padding: 12px; border: 1px solid #ddd; border-radius: 8px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center;';
                
                div.innerHTML = `
                    <div>
                        <strong>${camera.camera_name}</strong> (${camera.camera_id})
                        <p style="font-size: 12px; color: #666;">${camera.location || 'N/A'}</p>
                    </div>
                    <button onclick="selectCamera('${camera.camera_id}')" style="padding: 6px 12px; background: #667eea; color: white; border: none; border-radius: 4px; cursor: pointer;">
                        Chọn
                    </button>
                `;
                
                list.appendChild(div);
            });
        }
    }
}

async function selectCamera(cameraId) {
    const result = await apiCall(`/api/camera/select/${cameraId}`, 'POST');
    
    if (result && result.success) {
        showAlert(result.message, 'success');
    }
}

// ===== TAB 3: LIFTS =====

document.getElementById('liftForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const data = {
        floor: parseInt(document.getElementById('liftFloor').value),
        ip_address: document.getElementById('liftIp').value,
        port: parseInt(document.getElementById('liftPort').value)
    };
    
    const result = await apiCall('/api/config/lift', 'POST', data);
    
    if (result && result.success) {
        showAlert(result.message, 'success');
        document.getElementById('liftForm').reset();
        loadLiftsList();
    }
});

async function loadLiftsList() {
    const result = await apiCall('/api/devices?device_type=lift');
    
    if (result) {
        const list = document.getElementById('liftsList');
        if (list) {
            // Clear previous content but keep title
            const title = list.querySelector('h3');
            list.innerHTML = title ? title.outerHTML : '<h3>Danh Sách Lift</h3>';
            
            if (result.length === 0) {
                list.innerHTML += '<p style="color: #666;">Chưa có lift nào được cấu hình</p>';
            } else {
                result.forEach(device => {
                    const div = document.createElement('div');
                    div.style.cssText = 'padding: 12px; border: 1px solid #ddd; border-radius: 8px; margin-bottom: 10px;';
                    
                    const status = device.is_connected ? 
                        '<span style="color: #28a745;">🟢 Online</span>' : 
                        '<span style="color: #dc3545;">🔴 Offline</span>';
                    
                    div.innerHTML = `
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <strong>Lift Tầng ${device.floor}</strong>
                                <p style="font-size: 12px; color: #666;">${device.ip_address}:${device.port}</p>
                            </div>
                            <div>${status}</div>
                        </div>
                    `;
                    
                    list.appendChild(div);
                });
            }
        }
    }
}

// ===== TAB 4: FLOORS =====

document.getElementById('floorConfigForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    let slotPositions = {};
    try {
        slotPositions = JSON.parse(document.getElementById('slotPositions').value);
    } catch {
        showAlert('JSON không hợp lệ cho vị trí slot', 'error');
        return;
    }
    
    const data = {
        floor: parseInt(document.getElementById('floorSelect').value),
        steps_to_floor: parseInt(document.getElementById('floorSteps').value),
        slot_positions: slotPositions
    };
    
    const result = await apiCall('/api/config/floor', 'POST', data);
    
    if (result && result.success) {
        showAlert(result.message, 'success');
        document.getElementById('floorConfigForm').reset();
    }
});

// ===== TAB 5: DETECTION =====

async function startDetection() {
    const weightsPath = document.getElementById('weightsPath').value;
    
    const data = {
        weights_path: weightsPath,
        cameras: [
            {
                id: 'camera_0',
                source: 0,
                name: 'Webcam Mặc Định'
            }
        ]
    };
    
    const result = await apiCall('/api/detection/start', 'POST', data);
    
    if (result && result.success) {
        showAlert('Bắt đầu nhận diện thành công', 'success');
        document.getElementById('statusText').textContent = '✅ Nhận diện đang chạy';
        startDetectionLoop();
    } else {
        showAlert(result?.error || 'Lỗi bắt đầu nhận diện', 'error');
    }
}

function stopDetection() {
    // TODO: Implement stop detection
    showAlert('Dừng nhận diện', 'warning');
    document.getElementById('statusText').textContent = 'Nhận diện đã dừng';
}

async function startDetectionLoop() {
    // Thực hiện nhận diện liên tục từ camera
    const detectEvery = 1000; // 1 giây
    
    setInterval(async () => {
        const result = await apiCall('/api/detection/detect', 'POST');
        
        if (result && result.success) {
            console.log(`Detections: ${result.detections}`);
            
            if (result.detections > 0) {
                // Update preview hoặc thực hiện hành động
                console.log('Found plates:', result.data);
            }
        }
    }, detectEvery);
}

// ===== INITIALIZATION =====

document.addEventListener('DOMContentLoaded', function() {
    loadCamerasList();
    loadLiftsList();
});
