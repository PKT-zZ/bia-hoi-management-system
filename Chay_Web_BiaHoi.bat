@echo off
chcp 65001 >nul
title Bia Hoi Pho Co - Quan ly Quan Bia Hoi (OOAD RBAC)
cd /d "%~dp0"

echo ========================================================================
echo   HE THONG QUAN LY ^& PHUC VU QUAN BIA HOI (OOAD BT01 ^& WEB RBAC)
echo ========================================================================
echo.

set "PY_CMD="
python --version >nul 2>&1
if %errorlevel%==0 (
    set "PY_CMD=python"
) else (
    py -3 --version >nul 2>&1
    if %errorlevel%==0 (
        set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    echo [LOI] Khong tim thay Python 3 tren may tinh.
    echo Vui long cai dat Python 3.10+ tu https://www.python.org/downloads/
    echo va chon "Add Python to PATH" khi cai dat.
    echo.
    pause
    exit /b 1
)

echo [1/3] Kiem tra thu vien Python...
%PY_CMD% -c "import fastapi, uvicorn, sqlalchemy, reportlab" >nul 2>&1
if not %errorlevel%==0 (
    echo [!] Dang cai dat cac thu vien can thiet tu webapp\requirements.txt...
    %PY_CMD% -m pip install -r webapp\requirements.txt
    if not %errorlevel%==0 (
        echo [LOI] Cai dat thu vien that bai. Vui long kiem tra ket noi mang.
        pause
        exit /b 1
    )
)

echo [2/3] Tai khoan demo nhanh (Mat khau tat ca vai tro: 123456):
echo       - Chu quan   : chuquan
echo       - Quan ly    : quanly
echo       - Phuc vu    : phucvu1  (hoac phucvu2)
echo       - Bep/Quay   : bepquay
echo       - Thu ngan   : thungan
echo       - Khach hang : khachhang (hoac khachvip)
echo.
echo [3/3] Dang khoi dong may chu Web tai http://127.0.0.1:8000 ...
echo       Trinh duyet se tu dong mo sau 2 giay.
echo       Nhan Ctrl+C hoac dong cua so nay de tat Web Server.
echo ========================================================================
echo.

start "" /b cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:8000"
%PY_CMD% webapp\run.py

if not %errorlevel%==0 (
    echo.
    echo [!] Web server da dung voi ma loi %errorlevel%.
    pause
)
