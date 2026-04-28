// ===== Dashboard JS =====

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

async function loadDashboard() {
    const stats = await apiCall('/api/statistics');
    
    if (stats) {
        // Update statistics
        document.getElementById('totalParked').textContent = stats.parked_vehicles || 0;
        document.getElementById('totalAvailable').textContent = stats.available_slots || 0;
        
        const total = (stats.parked_vehicles || 0) + (stats.available_slots || 0);
        const usageRate = total > 0 ? Math.round((stats.parked_vehicles / total) * 100) : 0;
        
        document.getElementById('totalSlots').textContent = total;
        document.getElementById('usageRate').textContent = usageRate + '%';
        
        // Update floor status
        updateFloorsStatus(stats.parked_by_floor);
    }
    
    // Load vehicles
    const vehicles = await apiCall('/api/vehicles/parked');
    if (vehicles) {
        updateVehiclesTable(vehicles);
    }
    
    // Load devices
    const devices = await apiCall('/api/devices');
    if (devices) {
        updateDevicesList(devices);
    }
}

function updateFloorsStatus(parkedByFloor) {
    const floorsStatus = document.getElementById('floorsStatus');
    if (!floorsStatus) return;
    
    floorsStatus.innerHTML = '';
    
    for (let floor = 2; floor <= 3; floor++) {
        const count = parkedByFloor?.[floor] || 0;
        const maxSlots = 5;
        const percentage = Math.round((count / maxSlots) * 100);
        
        const status = count === maxSlots ? 'Đầy' : 
                       count > 0 ? `${maxSlots - count} trống` : 'Trống';
        
        const statusDiv = document.createElement('div');
        statusDiv.className = 'floor-status-item';
        statusDiv.innerHTML = `
            <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                <span>Tầng ${floor}</span>
                <span>${count}/${maxSlots}</span>
            </div>
            <div style="background: #eee; border-radius: 4px; height: 20px; overflow: hidden;">
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                            width: ${percentage}%; height: 100%; transition: width 0.3s;"></div>
            </div>
            <p style="font-size: 12px; color: #666; margin-top: 5px;">${status}</p>
        `;
        
        floorsStatus.appendChild(statusDiv);
    }
}

function updateVehiclesTable(vehicles) {
    const tbody = document.getElementById('vehiclesTableBody');
    if (!tbody) return;
    
    tbody.innerHTML = '';
    
    vehicles.forEach(vehicle => {
        const row = document.createElement('tr');
        const checkinTime = new Date(vehicle.check_in_time).toLocaleTimeString('vi-VN');
        
        row.innerHTML = `
            <td>${vehicle.license_plate}</td>
            <td>${vehicle.owner_name || 'N/A'}</td>
            <td>Tầng ${vehicle.floor}</td>
            <td>Slot ${vehicle.slot_number}</td>
            <td>${checkinTime}</td>
            <td>
                <button onclick="quickRetrieve(${vehicle.id})" style="padding: 6px 12px; background: #667eea; color: white; border: none; border-radius: 4px; cursor: pointer;">
                    Lấy
                </button>
            </td>
        `;
        
        tbody.appendChild(row);
    });
}

function updateDevicesList(devices) {
    const devicesList = document.getElementById('devicesList');
    if (!devicesList) return;
    
    devicesList.innerHTML = '';
    
    devices.forEach(device => {
        const status = device.is_connected ? 
            '<span style="color: #28a745;">🟢 Online</span>' : 
            '<span style="color: #dc3545;">🔴 Offline</span>';
        
        const deviceDiv = document.createElement('div');
        deviceDiv.style.cssText = 'padding: 12px; border: 1px solid #ddd; border-radius: 8px; margin-bottom: 10px;';
        deviceDiv.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <strong>${device.device_id}</strong> (${device.device_type})
                    <p style="font-size: 12px; color: #666;">${device.description || 'N/A'}</p>
                </div>
                <div>${status}</div>
            </div>
        `;
        
        devicesList.appendChild(deviceDiv);
    });
}

async function quickRetrieve(vehicleId) {
    if (confirm('Lấy xe này ra?')) {
        const result = await apiCall('/api/retrieve', 'POST', { vehicle_id: vehicleId });
        
        if (result && result.success) {
            alert(result.message);
            loadDashboard();
        } else {
            alert('Lỗi: ' + (result?.error || 'Không xác định'));
        }
    }
}

// Initial load
document.addEventListener('DOMContentLoaded', function() {
    loadDashboard();
    
    // Refresh mỗi 5 giây
    setInterval(loadDashboard, 5000);
});
