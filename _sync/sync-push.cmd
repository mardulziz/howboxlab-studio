@echo off
set /p MSG="Commit message (kosong = 'Sync update from Windows'): "
if "%MSG%"=="" set MSG=Sync update from Windows
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0SYNC_WINDOWS.ps1" push "%MSG%"
if errorlevel 1 (
    echo.
    echo [ERROR] Sync push gagal. Cek pesan di atas.
    pause
) else (
    timeout /t 3 >nul
)
