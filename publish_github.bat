@echo off
chcp 65001 >nul
title MediGuard Safe GitHub Publish and Word Auto-Fill
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\publish_github.ps1"
pause
