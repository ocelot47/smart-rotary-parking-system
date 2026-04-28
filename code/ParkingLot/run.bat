@echo off
REM Script chạy Hệ Thống Quản Lý Bãi Đỗ Xe

echo.
echo ====================================
echo   BAI DO XE THONG MINH
echo   Smart Parking Lot System
echo ====================================
echo.

REM Kiểm tra virtual environment
if not exist venv (
    echo Tao virtual environment...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Cài đặt dependencies
echo.
echo Kiem tra dependencies...
pip install -r requirements.txt -q

REM Chạy Flask app
echo.
echo Khoi dong server...
echo.
echo ====================================
echo Server dang chay tai:
echo   http://localhost:5000
echo.
echo Admin setup: http://localhost:5000/admin/setup
echo Dashboard:  http://localhost:5000/dashboard
echo ====================================
echo.

python app/__init__.py

pause
