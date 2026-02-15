@echo off
chcp 65001 >nul 2>&1
title MDFRecover Pro
echo.
echo   ╔══════════════════════════════════════╗
echo   ║       MDFRecover Pro Baslatici       ║
echo   ╚══════════════════════════════════════╝
echo.

:: Python kontrol
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo   [HATA] Python bulunamadi!
    echo   Lutfen Python 3.9+ yukleyin:
    echo   https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

:: Sanal ortam yoksa olustur + bagimlilik yukle
if not exist "venv\Scripts\activate.bat" (
    echo   [1/3] Sanal ortam olusturuluyor...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo   [2/3] Bagimliliklar yukleniyor...
    pip install -r requirements.txt --quiet
    echo   [3/3] Kurulum tamamlandi!
) else (
    call venv\Scripts\activate.bat
    echo   [OK] Ortam hazir.
)

echo.
echo   Uygulama baslatiliyor...
echo.
python main.py
