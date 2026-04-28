@echo off
REM Chạy cả Flask Server và GUI Tkinter

echo ========================================
echo Hệ Thống Quản Lý Bãi Đỗ Xe
echo ========================================

REM Kích hoạt virtual environment
call venv\Scripts\activate.bat

REM Chạy Flask server ở background
echo [1/2] Khởi động Flask Server...
start /B python run.py

REM Chờ server khởi động
timeout /t 3 /nobreak

REM Chạy GUI
echo [2/2] Khởi động GUI Ứng Dụng...
python gui_app.py

echo.
echo ========================================
echo Đã đóng ứng dụng
echo Flask Server vẫn chạy ở nền
echo ========================================
pause
