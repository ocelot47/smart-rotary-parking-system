#!/bin/bash
# Script chạy Hệ Thống Quản Lý Bãi Đỗ Xe - Linux/Mac

echo ""
echo "===================================="
echo "   BAI DO XE THONG MINH"
echo "   Smart Parking Lot System"
echo "===================================="
echo ""

# Kiểm tra virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Cài đặt dependencies
echo ""
echo "Checking dependencies..."
pip install -r requirements.txt -q

# Chạy Flask app
echo ""
echo "Starting server..."
echo ""
echo "===================================="
echo "Server is running at:"
echo "  http://localhost:5000"
echo ""
echo "Admin setup: http://localhost:5000/admin/setup"
echo "Dashboard:  http://localhost:5000/dashboard"
echo "===================================="
echo ""

python app/__init__.py
