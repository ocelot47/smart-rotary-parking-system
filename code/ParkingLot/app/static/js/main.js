// ===== API Helpers =====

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
        const result = await response.json();
        
        if (!response.ok) {
            showAlert(result.error || 'Lỗi kết nối', 'error');
            return null;
        }
        
        return result;
    } catch (error) {
        console.error('API Error:', error);
        showAlert('Lỗi kết nối server', 'error');
        return null;
    }
}

// ===== UI Helpers =====

function showAlert(message, type = 'success') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.textContent = message;
    
    document.body.insertBefore(alertDiv, document.body.firstChild);
    
    setTimeout(() => {
        alertDiv.remove();
    }, 3000);
}

function showCheckinModal() {
    document.getElementById('checkinModal').classList.add('show');
    loadCameras();
}

function closeCheckinModal() {
    document.getElementById('checkinModal').classList.remove('show');
}

function showRetrieveModal() {
    document.getElementById('retrieveModal').classList.add('show');
}

function closeRetrieveModal() {
    document.getElementById('retrieveModal').classList.remove('show');
}

// ===== CAMERA FUNCTIONS =====

async function loadCameras() {
    const result = await apiCall('/api/cameras');
    if (result) {
        const select = document.getElementById('cameraSelect');
        select.innerHTML = '<option value="">-- Chọn camera --</option>';
        
        result.forEach(cam => {
            const option = document.createElement('option');
            option.value = cam.camera_id;
            option.textContent = cam.camera_name;
            select.appendChild(option);
        });
    }
}

// ===== FORM HANDLERS =====

document.getElementById('checkinForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const data = {
        license_plate: document.getElementById('licensePlate').value,
        owner_name: document.getElementById('ownerName').value,
        owner_phone: document.getElementById('ownerPhone').value,
        vehicle_type: document.getElementById('vehicleType').value,
        camera_id: document.getElementById('cameraSelect').value
    };

    const result = await apiCall('/api/vehicle/checkin', 'POST', data);
    
    if (result && result.success) {
        showAlert(`Xe vào tầng ${result.floor}, slot ${result.slot}`, 'success');
        closeCheckinModal();
        document.getElementById('checkinForm').reset();
        updateStatistics();
    }
});

async function retrieveVehicle() {
    const plate = document.getElementById('retrieveLicensePlate').value;
    
    if (!plate) {
        showAlert('Vui lòng nhập biển số xe', 'warning');
        return;
    }

    // Tìm xe và lấy thông tin
    const vehicles = await apiCall('/api/vehicles/parked');
    if (vehicles) {
        const vehicle = vehicles.find(v => v.license_plate === plate);
        
        if (vehicle) {
            // Gửi request lấy xe
            const result = await apiCall('/api/retrieve', 'POST', { vehicle_id: vehicle.id });
            
            if (result && result.success) {
                showAlert('Xe sẵn sàng lấy!', 'success');
                closeRetrieveModal();
                document.getElementById('retrieveLicensePlate').value = '';
                updateStatistics();
            }
        } else {
            showAlert('Không tìm thấy xe', 'error');
        }
    }
}

// ===== STATISTICS =====

async function updateStatistics() {
    const stats = await apiCall('/api/statistics');
    
    if (stats) {
        document.getElementById('stat-parked').textContent = stats.parked_vehicles || 0;
        document.getElementById('stat-available').textContent = stats.available_slots || 0;
        document.getElementById('stat-left').textContent = stats.left_vehicles || 0;
        
        // Update floors info
        updateFloorsInfo(stats.parked_by_floor);
    }
}

function updateFloorsInfo(parkedByFloor) {
    const floorsGrid = document.getElementById('floorsGrid');
    if (!floorsGrid) return;
    
    floorsGrid.innerHTML = '';
    
    for (let floor = 2; floor <= 3; floor++) {
        const count = parkedByFloor?.[floor] || 0;
        const card = document.createElement('div');
        card.className = 'floor-card';
        card.innerHTML = `
            <h3>Tầng ${floor}</h3>
            <p>${count} xe</p>
            <p>5 slot</p>
        `;
        floorsGrid.appendChild(card);
    }
}

// ===== MODAL CLOSE =====

window.addEventListener('click', function(event) {
    const checkinModal = document.getElementById('checkinModal');
    const retrieveModal = document.getElementById('retrieveModal');
    
    if (event.target === checkinModal) {
        checkinModal.classList.remove('show');
    }
    if (event.target === retrieveModal) {
        retrieveModal.classList.remove('show');
    }
});

// ===== INITIALIZATION =====

document.addEventListener('DOMContentLoaded', function() {
    loadCameras();
    updateStatistics();
    
    // Refresh statistics mỗi 10 giây
    setInterval(updateStatistics, 10000);
});
