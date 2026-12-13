@echo off
chcp 65001 >nul
title MediGuard Automated Tests (G2 / G5 / G6 / G7)
cd /d "%~dp0"
echo ============================================================
echo   MediGuard Pytest Automated Test Suite
echo ============================================================
echo.
if not exist ".venv\Scripts\pytest.exe" (
    echo [ERROR] .venv not found. Please follow README.md to install dependencies.
    pause
    exit /b 1
)
".venv\Scripts\pytest.exe" -v
echo.
echo ============================================================
echo   Done! You can screenshot this window for G2 Page 7.
echo ============================================================
pause
