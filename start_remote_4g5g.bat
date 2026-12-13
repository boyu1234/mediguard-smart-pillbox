@echo off
chcp 65001 >nul
title MediGuard 4G/5G Remote Control Tunnel (Cloudflare)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_remote_tunnel.ps1"
if errorlevel 1 pause
