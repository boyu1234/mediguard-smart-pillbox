[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   藥安心 MediGuard 智慧藥盒系統 — 一鍵啟動器" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check .env
if (-not (Test-Path ".env")) {
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "[設定] 已自動從 .env.example 建立 .env" -ForegroundColor Green
    } else {
        Write-Host "[錯誤] 找不到 .env 或 .env.example！" -ForegroundColor Red
        Read-Host "按 Enter 鍵結束"
        exit 1
    }
}

# 2. Check .venv
$UvicornExe = Join-Path $ProjectRoot ".venv\Scripts\uvicorn.exe"
if (-not (Test-Path $UvicornExe)) {
    Write-Host "[錯誤] 找不到 .venv 虛擬環境（請先依 README.md 安裝套件）。" -ForegroundColor Red
    Read-Host "按 Enter 鍵結束"
    exit 1
}

# 3. Detect LAN IPv4 addresses (excluding loopback, link-local, VirtualBox 192.168.56.x)
$LanIps = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object {
        $_.IPAddress -notlike "127.*" -and
        $_.IPAddress -notlike "169.254.*" -and
        $_.IPAddress -notlike "192.168.56.*"
    } |
    Select-Object -ExpandProperty IPAddress -Unique

Write-Host "[本機瀏覽器網址]  http://127.0.0.1:8000" -ForegroundColor Green
if ($LanIps) {
    foreach ($ip in $LanIps) {
        Write-Host "[ESP32-S3 API 位址] http://$($ip):8000" -ForegroundColor Yellow
    }
} else {
    Write-Host "[提示] 尚未偵測到區網 IP，若要連線 ESP32-S3 請確認已連上 Wi-Fi。" -ForegroundColor Yellow
}
Write-Host ""
Write-Host "[ESP32-S3 預設熱點] SSID: MediGuard_24G  /  密碼: MediGuard2026!" -ForegroundColor Gray
Write-Host "[Web 測試帳號]      照護者: caregiver_demo / CaregiverDemo!2026" -ForegroundColor Gray
Write-Host "                    檢視者: viewer_demo    / ViewerDemo!2026" -ForegroundColor Gray
Write-Host ""

# 4. Check if port 8000 is already listening
$PortBusy = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($PortBusy) {
    Write-Host "[提示] 偵測到 8000 埠已在運行中，直接為你開啟瀏覽器..." -ForegroundColor Yellow
    Start-Process "http://127.0.0.1:8000"
    Read-Host "按 Enter 鍵關閉此視窗"
    exit 0
}

# 5. Open browser in background after 2 seconds while uvicorn starts
Start-Job -ScriptBlock {
    Start-Sleep -Seconds 2
    Start-Process "http://127.0.0.1:8000"
} | Out-Null

Write-Host "[啟動中] 伺服器啟動於 0.0.0.0:8000（按 Ctrl+C 可停止伺服器）..." -ForegroundColor Cyan
Write-Host ""
& $UvicornExe backend.main:app --host 0.0.0.0 --port 8000
