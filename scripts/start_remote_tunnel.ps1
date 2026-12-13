[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$Cloudflared = Join-Path $ProjectRoot "tools\cloudflared.exe"
$UvicornExe = Join-Path $ProjectRoot ".venv\Scripts\uvicorn.exe"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   藥安心 MediGuard — 跨網路 (4G/5G) 遠端即時控制通道" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Ensure backend server is running on port 8000
$PortBusy = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if (-not $PortBusy) {
    Write-Host "[啟動後端] 正在背景啟動 MediGuard 伺服器 (0.0.0.0:8000)..." -ForegroundColor Green
    Start-Process -FilePath $UvicornExe -ArgumentList "backend.main:app --host 0.0.0.0 --port 8000" -WorkingDirectory $ProjectRoot -WindowStyle Minimized
    Start-Sleep -Seconds 2
} else {
    Write-Host "[狀態] MediGuard 後端已在 8000 埠運行中" -ForegroundColor Green
}

# 2. Ensure cloudflared.exe exists
if (-not (Test-Path $Cloudflared)) {
    Write-Host "[下載中] 正在下載官方 cloudflared.exe..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Force -Path (Join-Path $ProjectRoot "tools") | Out-Null
    curl.exe -L --silent --show-error "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" -o $Cloudflared
}

Write-Host ""
Write-Host "[開啟跨網通道] 稍候 3 秒會出現專屬 https://xxxx.trycloudflare.com 網址！" -ForegroundColor Yellow
Write-Host "   → 手機可以直接開 4G/5G 行動網路（完全不同 Wi-Fi）打開該網址！" -ForegroundColor White
Write-Host "   → 自動使用 HTTPS ＋ WSS 加密零延遲 WebSocket 控制家裡的 ESP32-S3！" -ForegroundColor White
Write-Host "   → 按 Ctrl+C 可關閉外部連線通道。" -ForegroundColor Gray
Write-Host ""

& $Cloudflared tunnel --url http://127.0.0.1:8000
