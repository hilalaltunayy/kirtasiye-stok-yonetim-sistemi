@echo off
setlocal EnableExtensions
chcp 65001 >nul
rem ---------------------------------------------------------------------------
rem  Kırtasiye Stok Yönetim Sistemi - KURULUM
rem  - Python 3.10+ bulur, proje klasöründe .venv sanal ortamı oluşturur
rem  - Sabitlenmiş bağımlılıkları kurar (ilk kurulumda internet gerekir)
rem  - Veritabanı şemasını hazırlar; örnek veriyi YALNIZCA veritabanı boşsa yükler
rem  - Tekrar çalıştırılabilir: mevcut veriler SİLİNMEZ
rem  Kullanım: KURULUM.bat [--sessiz]   (--sessiz: sonda tuş beklemez)
rem ---------------------------------------------------------------------------
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "SESSIZ="
if /i "%~1"=="--sessiz" set "SESSIZ=1"

echo.
echo  ===== Kırtasiye Stok Yönetim Sistemi - Kurulum =====
echo  Klasör: %CD%
echo.

rem --- 1) Uyumlu Python'u bul (önce py başlatıcısı, sonra PATH) -------------
set "PY="
for %%V in (3.13 3.12 3.11 3.10 3.14) do (
    if not defined PY (
        py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
    )
)
if not defined PY (
    python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo  [HATA] Python 3.10 veya daha yeni bir sürüm bulunamadı.
    echo         https://www.python.org/downloads/ adresinden Python 3.12 veya 3.13 kurun.
    echo         Kurulumda "Add python.exe to PATH" seçeneğini işaretleyin.
    goto :hata
)
for /f "delims=" %%I in ('%PY% -c "import sys; print(sys.version.split()[0])"') do set "PYVER=%%I"
echo  [1/4] Python bulundu: %PYVER%  (%PY%)

rem --- 2) Sanal ortam ------------------------------------------------------
if exist ".venv\Scripts\python.exe" (
    echo  [2/4] Sanal ortam zaten var: .venv
) else (
    echo  [2/4] Sanal ortam oluşturuluyor: .venv
    %PY% -m venv .venv
    if errorlevel 1 (
        echo  [HATA] Sanal ortam oluşturulamadı.
        goto :hata
    )
)
set "VPY=%~dp0.venv\Scripts\python.exe"

rem --- 3) Bağımlılıklar ----------------------------------------------------
echo  [3/4] Bağımlılıklar kuruluyor (requirements.txt)...
"%VPY%" -m pip install --disable-pip-version-check --quiet -r requirements.txt
if errorlevel 1 (
    echo  [HATA] Bağımlılıklar kurulamadı. İnternet bağlantınızı kontrol edip tekrar deneyin.
    goto :hata
)

rem --- 4) Veritabanı (veri silinmez) ---------------------------------------
echo  [4/4] Veritabanı hazırlanıyor...
"%VPY%" manage.py init-db
if errorlevel 1 goto :hata
"%VPY%" manage.py seed
if errorlevel 1 goto :hata
"%VPY%" manage.py check
if errorlevel 1 goto :hata

echo.
echo  Kurulum tamamlandı. Uygulamayı başlatmak için BASLAT.bat dosyasını çalıştırın.
echo.
if not defined SESSIZ pause
exit /b 0

:hata
echo.
echo  Kurulum tamamlanamadı. Yukarıdaki mesajı kontrol edin.
if not defined SESSIZ pause
exit /b 1
