@echo off
chcp 65001 >nul
title MediGuard Smart Pillbox Launcher
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_server.ps1"
if errorlevel 1 pause
