@echo off
setlocal EnableExtensions
chcp 65001 >nul
rem ---------------------------------------------------------------------------
rem  Kırtasiye Stok Yönetim Sistemi - TESTLER
rem  - Geliştirme bağımlılıklarını (pytest, playwright) kurar
rem  - Playwright Chromium tarayıcısını indirir (ilk seferde internet gerekir)
rem  - Karakter kodlaması denetimi + unit, integration ve E2E testlerini çalıştırır
rem  - Testler geçici veritabanı kullanır; instance\stok.db'ye dokunmaz
rem  Kullanım: TEST_ET.bat [--hizli]   (--hizli: tarayıcı testlerini atlar)
rem ---------------------------------------------------------------------------
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "VPY=%~dp0.venv\Scripts\python.exe"

if not exist "%VPY%" (
    call "%~dp0KURULUM.bat" --sessiz
    if errorlevel 1 goto :hata
)

echo  [1/4] Test bağımlılıkları kontrol ediliyor...
"%VPY%" -m pip install --disable-pip-version-check --quiet -r requirements-dev.txt
if errorlevel 1 goto :hata

rem Not: parantezli bloklar içinde "(...)" içeren echo satırları bloğu erken kapatır;
rem bu yüzden dallanma etiketlerle yapılır.
set "HIZLI="
if /i "%~1"=="--hizli" set "HIZLI=1"
if defined HIZLI goto :tarayici_atla
echo  [2/4] Playwright Chromium kontrol ediliyor...
"%VPY%" -m playwright install chromium
if errorlevel 1 goto :hata
goto :kodlama
:tarayici_atla
echo  [2/4] Tarayıcı testleri atlanıyor: --hizli

:kodlama

echo  [3/4] Karakter kodlaması denetimi...
"%VPY%" scripts\check_encoding.py
if errorlevel 1 goto :hata

echo  [4/4] Testler çalışıyor...
if defined HIZLI (
    "%VPY%" -m pytest -m "not e2e" --cov --cov-report=term
) else (
    "%VPY%" -m pytest --cov --cov-report=term
)
if errorlevel 1 (
    echo.
    echo  BAŞARISIZ test var. Ayrıntılar yukarıda.
    goto :hata
)
echo.
echo  Tüm testler başarılı.
pause
exit /b 0

:hata
pause
exit /b 1
