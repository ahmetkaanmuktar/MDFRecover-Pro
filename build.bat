@echo off
chcp 65001 >nul 2>&1
echo ============================================================
echo   MDFRecover Pro - EXE Build Script
echo ============================================================
echo.

:: Sanal ortam kontrolü
if exist "venv\Scripts\activate.bat" (
    echo [*] Sanal ortam aktif ediliyor...
    call venv\Scripts\activate.bat
) else (
    echo [!] Sanal ortam bulunamadi. Sistem Python kullaniliyor.
)

:: Bağımlılıkları kontrol et
echo [*] Bagimliliklar kontrol ediliyor...
pip install -r requirements.txt --quiet

:: PyInstaller kontrolü
where pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] PyInstaller bulunamadi. Yukleniyor...
    pip install pyinstaller
)

echo.
echo [*] EXE olusturuluyor...
echo.

pyinstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name "MDFRecover Pro" ^
    --add-data "core;core" ^
    --add-data "ui;ui" ^
    --hidden-import "pyodbc" ^
    --hidden-import "pandas" ^
    --hidden-import "openpyxl" ^
    --hidden-import "reportlab" ^
    --hidden-import "reportlab.lib" ^
    --hidden-import "reportlab.pdfbase" ^
    --hidden-import "reportlab.platypus" ^
    --hidden-import "reportlab.pdfbase.ttfonts" ^
    --hidden-import "csv" ^
    --hidden-import "zipfile" ^
    --collect-submodules "reportlab" ^
    main.py

echo.
if exist "dist\MDFRecover Pro.exe" (
    echo ============================================================
    echo   BASARILI! EXE dosyasi olusturuldu:
    echo   dist\MDFRecover Pro.exe
    echo ============================================================
) else (
    echo [HATA] EXE olusturulamadi! Yukaridaki hatalari kontrol edin.
)

echo.
pause
