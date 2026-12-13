# 藥安心 MediGuard — ESP32-S3 智慧藥盒與服藥照護管理系統

> 115 年資訊管理實務專題（2 人小組）｜ESP32-S3-DevKitC-1 N16R8 × FastAPI × SQLite × Responsive Web App

## 專案特色與對應初審項目
- **防重複誤服與雙重驗證（G1）**：SG90 舵機實體鎖扣於排程視窗才自動解鎖；結合 `KY-018 光敏電阻開盒偵測`＋`實體確認按鈕` 雙重驗證服藥，服藥確認後立即重鎖，避免長輩短時間重複誤服。
- **藥品保存環境監控（G1 / G2）**：透過 `DHT11` 監測藥盒內部溫溼度，即時過濾異常壞封包（NaN／超出物理範圍），並依門檻分級（`normal` / `warning` / `critical`）透過 OLED、RGB LED、蜂鳴器與 Web 儀表板提醒。
- **嚴格後端權限控管 RBAC（G5）**：區分「主要照護者 (`caregiver`)」、「家屬檢視者 (`viewer`)」與「裝置金鑰 (`X-Device-Token`)」。權限驗證實作於後端 API，非僅隱藏前端按鈕；所有敏感資訊皆由環境變數載入且日誌自動遮罩（Redaction）。
- **斷線容錯與冪等保護（G7）**：ESP32-S3 支援選配 `DS3231 RTC` 離線精準計時與本地 20 筆事件佇列；恢復連線後補傳事件透過 `event_uuid` 唯一鍵防止重複寫入；遠端解鎖指令採一次性原子清除。

---

## 目錄結構
```text
mediguard-smart-pillbox/
├── .env.example                     # 環境變數範本（不含真實密碼／金鑰）
├── requirements.txt                 # Python 套件清單
├── backend/
│   ├── main.py                      # FastAPI 主程式與 REST API
│   ├── auth.py                      # PBKDF2-SHA256 密碼雜湊、HMAC Token 與裝置驗證
│   ├── database.py                  # SQLite 6 張關聯式資料表初始化與稽核日誌
│   ├── logging_config.py            # JSON 結構化日誌與敏感欄位遮罩（G5/G6）
│   ├── schemas.py                   # Pydantic 輸入驗證模型
│   ├── seed.py                      # 測試帳號、裝置與預設排程初始化腳本
│   └── services/pillbox_logic.py    # 核心業務純函式（G2 單元測試核心）
├── frontend/                        # 照護者與家屬 Web App（HTML / CSS / JS）
├── firmware/mediguard_esp32s3/
│   ├── config.example.h             # ESP32-S3 設定範本（需複製為 config.h）
│   └── mediguard_esp32s3.ino        # ESP32-S3-DevKitC-1 N16R8 完整韌體
├── scripts/
│   └── simulate_esp32.py            # 硬體模擬器（無實機時也能驗證 G7 全流程）
├── tests/
│   ├── test_pillbox_logic.py        # G2 核心邏輯與邊界值單元測試
│   ├── test_security_rbac.py        # G5 權限控管與日誌不洩漏測試
│   └── test_e2e_workflows.py        # G7 端到端流程、冪等與異常處理測試
└── docs/
    ├── HARDWARE_WIRING.md           # 硬體 BOM、ESP32-S3 安全腳位表與 LM2596S 供電指南
    └── PROPOSAL_GUIDE_2_MEMBERS.md  # 115年資管初審文件 2 人小組逐頁攻略與技術圖
```

---

## 新環境重建與執行步驟（對應 G4 版本重建與交付）

### 1. 前置軟體
- **Python 3.11 以上**（安裝時請勾選 `Add python.exe to PATH`）
- **Git**（用於版本控管與確認受評 commit）
- **Arduino IDE 2.x**（僅燒錄 ESP32-S3 韌體時需要）

### 2. 安裝相依套件與設定環境變數（Windows PowerShell）
```powershell
cd C:\Users\user\.gemini\antigravity\scratch\mediguard-smart-pillbox

# 建立並啟用虛擬環境
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 安裝後端與測試套件
pip install -r requirements.txt

# 複製環境變數範本（.env 已在 .gitignore 中，不會上傳至 GitHub）
Copy-Item .env.example .env
```

### 3. 執行自動化測試（G2 / G5 / G6 / G7）
```powershell
pytest -v
```
預期會通過 `test_pillbox_logic.py`、`test_security_rbac.py` 與 `test_e2e_workflows.py` 全部測試案例。

### 4. 啟動後端與前端 Web App
```powershell
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
啟動後開啟瀏覽器前往 `http://localhost:8000`：
- 本機受評測試帳號（由 `.env` 與 `backend/seed.py` 自動建立）：
  - **主要照護者 (`caregiver`)**：`caregiver_demo` / `CaregiverDemo!2026`
  - **家屬檢視者 (`viewer`，唯讀)**：`viewer_demo` / `ViewerDemo!2026`

### 5. 使用模擬器驗證硬體互動流程（選用）
在另一個終端機執行：
```powershell
.\.venv\Scripts\Activate.ps1
python scripts/simulate_esp32.py --scenario all
```
這會依序模擬：排程同步、正常溫溼度回報、高溫高濕警報、雙重確認服藥＋重複送出冪等保護，以及 DHT11 壞封包攔截。

### 6. 燒錄 ESP32-S3 實體開發板
1. 請先閱讀 `docs/HARDWARE_WIRING.md` 完成接線與 **LM2596S 5.0V 調壓校正**。
2. 將 `firmware/mediguard_esp32s3/config.example.h` 複製為 `config.h`，填入 2.4GHz Wi-Fi 與電腦區網 IP。
3. 在 Arduino IDE 選擇開發板 `ESP32S3 Dev Module`（Flash Size: `16MB (128Mb)`、PSRAM: `OPI PSRAM`），安裝程式庫並上傳。
