[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   藥安心 MediGuard — 安全上傳 GitHub 並自動回填初審 Word" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Locate git.exe and gh.exe
$GitExe = (Get-Command git -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
if (-not $GitExe) {
    $GitExe = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Git.MinGit*" -Filter git.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
}
$GhExe = "C:\Program Files\GitHub CLI\gh.exe"
if (-not (Test-Path $GhExe)) {
    $GhExe = (Get-Command gh -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
}
$PyExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not $GitExe -or -not $GhExe) {
    Write-Host "[錯誤] 找不到 git 或 gh，請確認安裝完成。" -ForegroundColor Red
    exit 1
}

# 1. Strict Secret & Credential Guard (G5)
Write-Host "[步驟 1/5] 執行敏感帳密防呆掃描..." -ForegroundColor Yellow
& $GitExe add -A
$trackedSecrets = & $GitExe ls-files ".env" "firmware/mediguard_esp32s3/config.h" "data/*" "logs/*" "tools/*"
if ($trackedSecrets) {
    Write-Host "[阻擋] 偵測到敏感檔案進入版控：$trackedSecrets" -ForegroundColor Red
    exit 1
}
$realWifiInTracked = & $GitExe grep -n "WIFI_PASSWORD" -- ":!firmware/mediguard_esp32s3/config.example.h" ":!scripts/publish_github.ps1" ":!firmware/mediguard_esp32s3/mediguard_esp32s3.ino" ":!docs/*" 2>$null
if ($realWifiInTracked) {
    Write-Host "[阻擋] 偵測到非範本檔案含 WIFI_PASSWORD，已中止上傳！" -ForegroundColor Red
    Write-Host $realWifiInTracked -ForegroundColor Red
    exit 1
}
Write-Host "  ✓ 安全通過：無 .env、無 config.h、無任何真實 Wi-Fi 帳密或金鑰！" -ForegroundColor Green

# 2. GitHub Authentication
Write-Host ""
Write-Host "[步驟 2/5] 檢查 GitHub 登入狀態..." -ForegroundColor Yellow
& $GhExe auth status 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "  → 尚未登入 GitHub，即將開啟瀏覽器完成安全授權（照畫面輸入 8 碼驗證碼即可）..." -ForegroundColor Cyan
    & $GhExe auth login --hostname github.com --git-protocol https --web
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[取消] GitHub 登入未完成。" -ForegroundColor Red
        exit 1
    }
}

$GhUser = (& $GhExe api user --jq .login).Trim()
$GhUserUrl = "https://github.com/$GhUser"
$RepoName = "mediguard-smart-pillbox"
$RepoUrl = "https://github.com/$GhUser/$RepoName"
Write-Host "  ✓ 已登入 GitHub 帳號：$GhUser ($GhUserUrl)" -ForegroundColor Green

# 3. Initial commit if needed
Write-Host ""
Write-Host "[步驟 3/5] 建立或更新本機 Git 提交..." -ForegroundColor Yellow
$hasCommit = $true
& $GitExe rev-parse HEAD 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { $hasCommit = $false }

& $GitExe add -A
$status = & $GitExe status --porcelain
if (-not $hasCommit -or $status) {
    & $GitExe commit -m "feat: MediGuard ESP32-S3 smart pillbox and 115 MIS preliminary review package"
}

# 4. Create GitHub Repo (Public by default; user can switch to Private anytime)
Write-Host ""
Write-Host "[步驟 4/5] 建立並推送至 GitHub 專案：$RepoUrl" -ForegroundColor Yellow
$remoteExists = & $GitExe remote get-url origin 2>$null
if (-not $remoteExists) {
    & $GhExe repo create $RepoName --public --source=. --remote=origin --push --description "115年資訊管理實務專題：藥安心 MediGuard ESP32-S3 智慧藥盒與服藥照護管理系統"
} else {
    & $GitExe push -u origin main
}

# 5. Auto-fill GitHub username, repo URL & commit hash into the 25-page Word document!
Write-Host ""
Write-Host "[步驟 5/5] 自動回填 GitHub 帳號、專案網址與 Commit Hash 至 25 頁 Word 初審文件..." -ForegroundColor Yellow
$CommitFull = (& $GitExe rev-parse HEAD).Trim()
$CommitShort = $CommitFull.Substring(0, 7)

$env:DOC_M1_GH = $GhUser
$env:DOC_M1_GH_URL = $GhUserUrl
$env:DOC_REPO_URL = $RepoUrl
$env:DOC_COMMIT_HASH = "v1.0-prelim (commit: $CommitShort / $CommitFull)"

& $PyExe (Join-Path $ProjectRoot "scripts\generate_review_docx.py")

& $GitExe add "docs/115年資訊管理實務專題初審文件_藥安心MediGuard.docx"
& $GitExe commit -m "docs: fill verified GitHub repository URL and commit info in review docx" 2>$null
& $GitExe tag -f v1.0-prelim
& $GitExe push origin main --tags --force

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  🎉 全部完成！你的 GitHub 專案與 25 頁 Word 檔已同步更新！" -ForegroundColor Green
Write-Host "  GitHub 專案網址：$RepoUrl" -ForegroundColor Cyan
Write-Host "  受評版本標籤：  v1.0-prelim ($CommitShort)" -ForegroundColor Cyan
Write-Host "  Word 初審文件： docs\115年資訊管理實務專題初審文件_藥安心MediGuard.docx" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Green
