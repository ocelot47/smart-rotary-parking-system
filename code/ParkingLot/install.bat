@echo off
REM Script cài đặt dependencies cho Parking Lot System

echo.
echo ========================================
echo CÀI ĐẶT HỆ THỐNG QUẢN LÝ BÃI ĐỖ XE
echo ========================================
echo.

REM Kiểm tra Python
python --version
if errorlevel 1 (
    echo ❌ Python chưa được cài đặt!
    pause
    exit /b 1
)

echo ✓ Python đã cài đặt

REM Tạo virtual environment
echo.
echo [1/3] Tạo virtual environment...
if exist venv (
    echo ✓ Virtual environment đã tồn tại
) else (
    python -m venv venv
    if errorlevel 1 (
        echo ❌ Không thể tạo venv!
        pause
        exit /b 1
    )
    echo ✓ Virtual environment tạo thành công
)

REM Kích hoạt venv
echo.
echo [2/3] Kích hoạt virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo ✓ Nâng cấp pip...
python -m pip install --upgrade pip

REM Cài đặt requirements
echo.
echo [3/3] Cài đặt dependencies...
pip install -r requirements.txt

if errorlevel 1 (
    echo ❌ Lỗi cài đặt dependencies!
    pause
    exit /b 1
)

echo.
echo ========================================
echo ✅ CÀI ĐẶT THÀNH CÔNG!
echo ========================================
echo.
echo Lần sau chỉ cần chạy: run_gui.bat
echo.
pause
