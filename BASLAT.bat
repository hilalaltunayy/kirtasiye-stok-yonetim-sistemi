@echo off
setlocal EnableExtensions
chcp 65001 >nul
rem ---------------------------------------------------------------------------
rem  Kırtasiye Stok Yönetim Sistemi - BAŞLAT
rem  - Proje sanal ortamını kullanır; kurulum yoksa KURULUM.bat'a yönlendirir
rem  - Uygulamayı yalnızca bu bilgisayarda (127.0.0.1) başlatır, debug KAPALI
rem  - Port 5050 doluysa sıradaki boş portu seçer, tarayıcıyı otomatik açar
rem  - Veriler instance\stok.db dosyasında korunur
rem ---------------------------------------------------------------------------
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "VPY=%~dp0.venv\Scripts\python.exe"

if not exist "%VPY%" (
    echo  Kurulum bulunamadı. Önce kurulum yapılacak...
    call "%~dp0KURULUM.bat" --sessiz
    if errorlevel 1 goto :hata
)

"%VPY%" -c "import flask, waitress" >nul 2>&1
if errorlevel 1 (
    echo  Bağımlılıklar eksik. Kurulum tamamlanıyor...
    call "%~dp0KURULUM.bat" --sessiz
    if errorlevel 1 goto :hata
)

"%VPY%" run.py %*
if errorlevel 1 goto :hata
exit /b 0

:hata
echo.
echo  Uygulama başlatılamadı. Yukarıdaki mesajı kontrol edin.
pause
exit /b 1
