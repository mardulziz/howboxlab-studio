@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0SYNC_WINDOWS.ps1" pull
if errorlevel 1 (
    echo.
    echo [ERROR] Sync pull gagal. Cek pesan di atas.
    pause
) else (
    timeout /t 3 >nul
)
