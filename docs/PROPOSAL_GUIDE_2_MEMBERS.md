# 《115 年資訊管理實務專題初審文件》2 人小組實戰對照指南與範本

本文件嚴格對應系上《115 年資訊管理實務專題初審文件》的頁碼規定與配分標準，專為 **2 人小組** 調整頁碼，並將所有技術圖、資安查核、測試案例直接對齊本專案實際程式碼，確保**「文件、測試、展示、GitHub 受評版本」四者完全一致**。

---

## 一、2 人小組頁碼總表（取代原第 2 頁之四人範例表）

> 規則提醒：團體頁碼固定為第 **3–16 頁**；個人頁 P1–P4 依 2 人調整為每人每項一頁（第 **17–24 頁**）；參考資料與 GitHub 連結為第 **25 頁**。字體須為**中文標楷體、英文 Times New Roman**。

| 頁碼 | 項目 | 指定主題 | 配分 |
| --- | --- | --- | --- |
| 3 | G1 | 目標使用者與市面上可完成同一工作的 App | 14 分（第 3–5 頁合計） |
| 4 | G1 | 主要任務與本次範圍 | 同上 |
| 5 | G1 | 怎樣才算完成 | 同上 |
| 6 | G2 | 測試案例與預期結果 | 12 分（第 6–7 頁合計） |
| 7 | G2 | 測試結果與發現錯誤的例子 | 同上 |
| 8 | G3 | 系統架構圖 | 12 分（第 8–12 頁合計） |
| 9 | G3 | 資料流程圖 | 同上 |
| 10 | G3 | ERD 或等效資料關係圖 | 同上 |
| 11 | G3 | 外部依賴與存取範圍 | 同上 |
| 12 | G3 | 設計選擇與實際結果 | 同上 |
| 13 | G4 | 受評版本與重建結果 | 6 分 |
| 14 | G5 | 資料保護與實際查核 | 12 分 |
| 15 | G6 | 系統紀錄與錯誤原因 | 4 分 |
| 16 | G7 | 整套流程與失敗情況驗證 | 10 分 |
| 17–18 | P1 | 系統理解與設計理由（組員 1：第 17 頁；組員 2：第 18 頁） | 12 分（個人） |
| 19–20 | P2 | 個人成果與責任（組員 1：第 19 頁；組員 2：第 20 頁） | 6 分（個人） |
| 21–22 | P3 | 程式審查與驗證（組員 1：第 21 頁；組員 2：第 22 頁） | 8 分（個人） |
| 23–24 | P4 | 問題處理與回歸驗證（組員 1：第 23 頁；組員 2：第 24 頁） | 4 分（個人） |
| 25 | 來源 | 參考資料與 GitHub 連結（小組儲存庫、受評 commit、2 位組員帳號） | 僅供核對 |

---

## 二、2 人小組建議分工（確保 P1–P4 現場核對都能答出細節）

- **組員 1（硬體與邊緣端負責人）**：ESP32-S3 接線與 LM2596S 電源設計、DHT11/KY-018/SG90/OLED/RGB/蜂鳴器/按鈕整合、`mediguard_esp32s3.ino` 韌體（排程開鎖狀態機、DS3231 RTC 離線計時、20 筆離線補傳佇列）、`scripts/simulate_esp32.py` 模擬驗證。
- **組員 2（後端、資料庫與 Web App 負責人）**：SQLite 6 張資料表 ERD 設計、FastAPI REST API、`backend/services/pillbox_logic.py` 核心邏輯、`backend/auth.py` 身分驗證與 RBAC 權限控管、`backend/logging_config.py` 日誌遮罩、前端 Web App 與 Pytest 測試套件。
- **共同核對（交叉審查，對應 G4 / G7 / P3）**：組員 1 在自己的乾淨電腦依 `README.md` 重建組員 2 的後端並跑測試；組員 2 協助檢視硬體同步 JSON 契約並執行跨角色實測。

---

## 三、團體頁（第 3–16 頁）撰寫草稿與技術圖

### 第 3 頁｜G1 目標使用者與市面上可完成同一工作的 App
- **目標使用者**：需要協助家中慢性病長輩（高血壓、糖尿病等）按時服藥的**上班族子女（主要照護者）**，以及需要共同關心但不可亂改排程的**其他家屬（檢視者）**。
- **真實需求觀察（⚠️ 請務必替換成你們實際訪談家中長輩或親友的真實日期、對象與對話！）**：
  - *範例模板*：「於 115 年 X 月 X 日訪談家中患有高血壓的長輩與主要照顧者（母親），發現兩大痛點：(1) 長輩常不確定早上是否已吃過降血壓藥，曾有重複服藥疑慮；(2) 台灣夏季浴室／客廳悶熱潮濕，傳統塑膠分裝盒無法提醒藥品受潮變質，上班時也無法遠端確認長輩是否真的開盒吃藥。」
- **市面可完成同一工作的 App 比較**：
  - **競品名稱 1：Medisafe（服藥提醒 App）**
    - 已滿足需求：可設定多時段服藥推播提醒、記錄服藥歷史、通知家屬（Medfriend）。
    - 尚未滿足需求（舉例）：僅靠長輩手動在手機點擊「已服用」，長輩常忘記帶手機或誤觸確認，**無法在實體層面防止短時間重複取藥，也無法偵測盒蓋是否真的開啟或監控藥品保存溫溼度**。
  - **競品名稱 2：市售藍牙／Wi-Fi 智慧藥盒（如 Hero / LiveFine）**
    - 已滿足需求：實體分格與定時鬧鈴提醒。
    - 尚未滿足需求：硬體售價高達 NT\$2,500–6,000（部分採月費訂閱制），缺乏開源可自訂的藥品保存溫溼度（DHT11）告警與細緻家屬唯讀權限分級。

### 第 4 頁｜G1 主要任務與本次範圍
- **主要任務操作流程（「設定排程 → 到時解鎖雙重確認服藥 → 家屬查核」）**：
  1. 主要照護者登入 Web App，新增一筆服藥排程（藥名、劑量、時間、允許視窗）。
  2. ESP32-S3 智慧藥盒透過 `/api/device/sync/MEDIBOX-001` 自動同步最新排程與溫溼度門檻。
  3. 抵達服藥視窗時，ESP32-S3 驅動 SG90 解鎖、藍燈亮起、蜂鳴器提醒、OLED 顯示 `TAKE MED!`。
  4. 長輩開啟盒蓋取藥（KY-018 光敏電阻偵測進光量變化）並按下實體「確認服藥」按鈕，SG90 立即上鎖防止重複誤服，並將雙重確認事件回傳後端存入資料庫。
  5. 照護者與家屬檢視者於 Web App 即時檢視服藥遵從率、開盒驗證狀態與盒內溫溼度。
- **本次已完成功能與優先順序理由**：優先完成「排程管理、SG90 防誤服鎖扣、KY-018 開盒＋按鈕雙重確認、DHT11 溫溼度分級告警、照護者／檢視者 RBAC 權限、離線佇列與冪等同步」，因這些為解決誤服、漏服與藥品變質的核心最小可行產品（MVP）。
- **目前使用限制與使用者配合事項**：(1) 目前為單一主藥艙鎖扣原型，尚未分 7 日多格獨立馬達；(2) 裝置僅支援 2.4GHz Wi-Fi；(3) 使用者需固定將藥盒置於有穩定供電處，且服藥後須蓋上盒蓋並按確認鍵。

### 第 5 頁｜G1 怎樣才算完成
- **完成條件（驗收標準）**：
  1. 照護者新增排程後 15 秒內 ESP32-S3 同步成功。
  2. 服藥視窗內 SG90 解鎖、開盒＋按鍵後 5 秒內上鎖，且資料庫僅產生 1 筆含 `lid_opened_confirmed=1` 與 `button_confirmed=1` 的紀錄；同一排程當日再次觸發不得解鎖。
  3. 濕度或溫度超標時，Web App 顯示警示橫幅且硬體紅／黃燈與蜂鳴器正確連動。
- **與市面 App（Medisafe）相同情境比較方式**：規劃由相同受測者（2 位組員模擬長輩＋照護者，或邀請家人試用 3 天），在相同 3 筆每日排程下，比較「忘記點手機但已實體開盒」「重複誤觸」「無 Wi-Fi 時是否仍準時提醒」三項指標。
- **異常回應規則**：空白欄位、非 `HH:MM` 時間、超出 5–180 分鐘視窗皆回傳 HTTP 422 明確中文錯誤；重複排程回傳 HTTP 409；斷網時 ESP32 存入本地 20 筆佇列並亮黃燈，恢復後補傳。
- **條件確認狀況（⚠️ 請填寫你們實際找指導老師或受訪家屬確認的紀錄）**：已達成核心排程、雙重驗證、環境警示與權限控管；尚未達成多病患多藥盒切換與 LINE 官方推播（列為複審目標）。

### 第 6 頁｜G2 測試案例與預期結果
- **出錯會嚴重影響使用者的核心判斷（皆集中於 `backend/services/pillbox_logic.py`）**：
  1. `evaluate_dose_window()`：若跨日時間差或「當日已服藥 (`already_taken_today=True`)」判斷錯誤，將導致長輩重複誤服或無法領藥。
  2. `evaluate_environment_alert()`：若 DHT11 壞封包（`NaN`、溫度 `-5°C` 或濕度 `150%`）未攔截，會誤觸警報或污染歷史資料。
  3. `validate_schedule_input()`：空白藥名、非法時間（`24:00`、`08:60`）、超出視窗範圍（`<5` 或 `>180` 分鐘）或大小寫不同之重複排程。
  4. `evaluate_lid_open()`：ADC 讀值超出 ESP32-S3 12-bit 範圍（`0–4095`）之邊界保護。
  5. `calculate_adherence_rate()`：總排程數為 0 不可除以零、已服次數大於總次數須拒絕。
- **測試案例對照表**（對應 `tests/test_pillbox_logic.py`、`tests/test_security_rbac.py`、`tests/test_e2e_workflows.py`）：整理輸入資料、預期輸出與對應需求來源。

### 第 7 頁｜G2 測試結果與發現錯誤的例子
- **受評版本實測結果（已於本機 Python 3.12.14 + pytest 8.3.4 實測完成）**：
  - 執行指令：`.venv\Scripts\pytest.exe -v`
  - 實測結果：**37 passed, 0 failed（耗時 1.56 秒）**，涵蓋 `test_pillbox_logic.py`（31 項核心邏輯與邊界值）、`test_security_rbac.py`（4 項資安 RBAC 與日誌遮罩）及 `test_e2e_workflows.py`（2 項端到端與冪等流程）。
- **能抓到程式錯誤的實證例子（突變測試實測紀錄）**：
  - 於測試環境刻意使 `evaluate_dose_window()` 忽略 `already_taken_today=True` 防重複服藥判斷，執行 `pytest -q tests/test_pillbox_logic.py -k test_anti_double_dosing`，該測試立即失敗並輸出：
    `AssertionError: assert True is False (+ where True = DoseWindowResult(allowed_to_unlock=True, status='open_window', minutes_diff=10).allowed_to_unlock)`（退出碼 `1`）。
  - 還原程式後重新執行完整測試，37 項全數恢復通過，證明單元測試能有效攔截高風險誤服邏輯錯誤且無誤判。
- **尚未測試的重要情況**：實體馬達長期卡機構之機械負載壽命、同時 50 台以上藥盒高併發寫入 SQLite 的鎖定延遲（已列為後續效能測試項目）。

---

### 第 8 頁｜G3 系統架構圖（一頁一圖原則）

```mermaid
flowchart TB
    subgraph Client["使用者端（瀏覽器 / 手機）"]
        WebUI["MediGuard Web App<br/>(HTML / CSS / JS)<br/>照護者 & 家屬檢視者"]
    end

    subgraph Server["後端伺服器（自開發 Python FastAPI）"]
        API["REST API 與 RBAC 權限閘道<br/>(backend/main.py, auth.py)"]
        Logic["核心驗證與告警邏輯<br/>(services/pillbox_logic.py)"]
        LogMod["JSON 日誌與敏感遮罩<br/>(logging_config.py)"]
        DB[("SQLite 關聯式資料庫<br/>6 張資料表")]
    end

    subgraph Edge["ESP32-S3 智慧藥盒硬體端（自開發韌體）"]
        MCU["ESP32-S3-DevKitC-1 N16R8<br/>排程狀態機＋20筆離線佇列"]
        Sensors["感測與輸入<br/>DHT11 / KY-018 / 按鈕x3 / DS3231"]
        Actuators["執行與輸出<br/>SG90(經LM2596S 5V) / OLED / RGB / 蜂鳴器"]
    end

    subgraph External["外部服務"]
        NTP["NTP 校時伺服器<br/>(pool.ntp.org)"]
    end

    WebUI -- "HTTPS/HTTP REST + Bearer JWT" --> API
    API --> Logic
    API --> DB
    API --> LogMod
    MCU -- "Wi-Fi HTTP REST + X-Device-Token" --> API
    MCU -- "UDP 123 開機校時" --> NTP
    Sensors --> MCU
    MCU --> Actuators
```

- **圖下說明重點**：自開發模組為 Web App、FastAPI 後端、核心邏輯、SQLite Schema 與 ESP32-S3 韌體；外部套件與硬體為 FastAPI/Uvicorn/Pytest、Arduino 感測程式庫與 NTP 校時服務。
- **略去細節**：未繪出 LM2596S 降壓共地電路細節（詳見硬體接線文件）與 HTTP Middleware 的 Request ID 追蹤流程。

---

### 第 9 頁｜G3 資料流程圖（以「到時開鎖 → 雙重確認服藥 → 同步紀錄」為例）

```mermaid
flowchart LR
    A["照護者登入 Web App<br/>新增服藥排程"] --> B{"後端權限與格式檢查<br/>require_caregiver()<br/>validate_schedule_input()"}
    B -- "非 caregiver (403)<br/>或格式錯 (422/409)" --> B_ERR["拒絕寫入＋寫入 audit_logs<br/>前端顯示中文錯誤提示"]
    B -- "通過" --> DB1[("寫入 medication_schedules")]
    DB1 --> C["ESP32-S3 定期同步<br/>GET /api/device/sync"]
    C -- "驗證 X-Device-Token" --> D["本機快取排程＋到時驅動 SG90 解鎖"]
    D --> E["長輩開盒 (KY-018) ＋ 按確認鍵"]
    E --> F{"Wi-Fi 連線正常?"}
    F -- "斷線" --> Q["暫存本機 offlineQueue<br/>(附唯一 event_uuid)<br/>OLED 顯示 OFFL"]
    Q -- "連線恢復自動補傳" --> G
    F -- "正常" --> G["POST /api/device/events"]
    G --> H{"驗證 Token ＆ 檢查<br/>event_uuid 是否重複"}
    H -- "重複重送" --> DUP["冪等回傳 duplicate=true<br/>不重複新增資料"]
    H -- "新事件" --> DB2[("寫入 adherence_logs<br/>與 audit_logs")]
    DB2 --> UI["照護者／檢視者儀表板<br/>更新服藥紀錄與遵從率"]
```

- **圖下說明**：權限檢查點位於 `require_caregiver()` 與 `authenticate_device()`；失敗時回傳明確錯誤碼並維持資料庫原子回滾（`conn.rollback()`），不殘留半成品資料。

---

### 第 10 頁｜G3 ERD 實體關係圖（SQLite 關聯式資料庫）

```mermaid
erDiagram
    users ||--o{ medication_schedules : "creates (created_by)"
    devices ||--o{ medication_schedules : "has (device_id)"
    devices ||--o{ adherence_logs : "records (device_id)"
    devices ||--o{ environment_readings : "reports (device_id)"
    medication_schedules ||--o{ adherence_logs : "matches (schedule_id, nullable)"

    users {
        INTEGER id PK
        TEXT username UK
        TEXT password_hash
        TEXT display_name
        TEXT role "caregiver | viewer"
        TEXT created_at
    }
    devices {
        INTEGER id PK
        TEXT device_code UK
        TEXT name
        TEXT api_token_hash
        REAL temp_max
        REAL humidity_max
        INTEGER light_open_threshold
        INTEGER is_locked
        TEXT pending_command
        TEXT last_seen_at
    }
    medication_schedules {
        INTEGER id PK
        INTEGER device_id FK
        TEXT med_name
        TEXT dosage
        TEXT scheduled_time "HH:MM"
        INTEGER window_minutes
        INTEGER is_active
        INTEGER created_by FK
        TEXT created_at
    }
    adherence_logs {
        INTEGER id PK
        TEXT event_uuid UK "冪等防重複鍵"
        INTEGER device_id FK
        INTEGER schedule_id FK
        TEXT event_type
        INTEGER lid_opened_confirmed
        INTEGER button_confirmed
        TEXT recorded_at
        TEXT synced_at
        TEXT note
    }
    environment_readings {
        INTEGER id PK
        INTEGER device_id FK
        REAL temperature
        REAL humidity
        INTEGER light_raw
        INTEGER lid_is_open
        TEXT alert_level "normal|warning|critical"
        TEXT recorded_at
    }
    audit_logs {
        INTEGER id PK
        TEXT actor_type "user|device|system"
        TEXT actor_id
        TEXT action
        TEXT target
        TEXT status "success|denied|error"
        TEXT detail
        TEXT created_at
    }
```

- **資料完整性防呆說明**：啟用 `PRAGMA foreign_keys = ON`；`adherence_logs.event_uuid` 設為 `UNIQUE` 防止斷線重送重複入庫；`users.role`、`event_type`、`alert_level` 皆設資料庫層級 `CHECK` 約束；`audit_logs` 刻意採獨立稽核表（不強綁外鍵），避免刪除排程或登入失敗（未知帳號）時無法留存紀錄。

---

### 第 11 頁｜G3 外部依賴與存取範圍

| 依賴項目 | 類型 | 提供功能 | 資料讀寫存取範圍 | 故障或版本異動時的處理 |
| --- | --- | --- | --- | --- |
| **SQLite 3** | 嵌入式關聯資料庫 | 儲存使用者、裝置、排程、環境與稽核紀錄 | 僅後端服務本機讀寫單一 `.db` 檔 | 交易失敗自動 `rollback()`，避免髒資料 |
| **FastAPI / Uvicorn / Pydantic** | Python 套件 | HTTP API、輸入型別驗證與靜態檔服務 | 依端點 RBAC 驗證後操作資料庫 | `requirements.txt` 鎖定版本號（如 `fastapi==0.115.6`） |
| **Arduino 感測程式庫 (Adafruit SSD1306/DHT/RTClib/ESP32Servo/ArduinoJson)** | 韌體套件 | 驅動 OLED、DHT11、DS3231、舵機與 JSON 序列化 | 僅讀取實體硬體腳位與組裝 JSON | 若 DHT11 讀回 `NaN` 則跳過上傳；若 DS3231 未接則自動降級使用 NTP |
| **NTP (pool.ntp.org)** | 外部網路校時 | 開機對時取得 UTC+8 正確時間 | 僅唯讀時間封包，不傳送任何個資 | 若斷網無法校時，由 DS3231 RTC 持續提供精準時間 |

---

### 第 12 頁｜G3 設計選擇與實際結果
- **重要設計選擇 1（軟體架構）**：採用 **FastAPI + SQLite + HTTP REST（含 `event_uuid` 冪等鍵）**，而非建置獨立 MQTT Broker + MySQL Server。
  - 選擇理由：2 人小組需兼顧硬體與 G4 乾淨環境一鍵重建；SQLite 免架設額外資料庫伺服器，Pytest 可在毫秒內建立隔離暫存資料庫；REST 搭配 `event_uuid` 即可達成高可靠離線補傳。
  - 限制：高併發多裝置同時寫入時 SQLite 單寫入鎖效能不如 PostgreSQL（若未來商業化可替換資料庫驅動）。
- **重要設計選擇 2（硬體電源與腳位）**：以 **LM2596S 獨立 5V 供電給 SG90＋到位後 `detach()`**，且將 KY-018 配置在 **ADC1 (GPIO 4)** 並避開 N16R8 OPI PSRAM 腳位（GPIO 33–37）。
- **最難修改與複雜度分析**：最易受需求牽動的部分為 `firmware/mediguard_esp32s3/mediguard_esp32s3.ino` 的排程與按鈕狀態機（同時處理非阻塞蜂鳴器、OLED 更新、按鈕防彈跳與離線佇列）；我們將「純商業判斷」全數抽離至後端 `pillbox_logic.py`（單一函式均小於 45 行、分支清晰），大幅降低測試與修改成本。

---

### 第 13 頁｜G4 受評版本與重建結果
- **受評版本一致性**：於 GitHub 建立專屬版本標籤（例如 `v1.0-prelim`）並記錄完整 40 碼 Commit Hash，文件、測試、展示皆使用此同一版本。
- **重建步驟（不含密碼或金鑰）**：完整列於 `README.md`（安裝 Python 3.11+ → 建立 `.venv` → `pip install -r requirements.txt` → 複製 `.env.example` 為 `.env` → `pytest -v` → `uvicorn backend.main:app`）。
- **交叉重建紀錄（⚠️ 請由未寫後端的組員 1 在另一台電腦實測後填寫）**：記錄哪些步驟一次成功、是否遇過 PowerShell 執行原則（`Set-ExecutionPolicy`）或防火牆放行 8000 port 等需協助細節。
- **交付前檢查清單**：確認 `.env` 與 `config.h` 未進版控、`pytest -v` 全數通過、README 步驟與最新程式碼一致（由組員 1 與組員 2 人工交叉核對）。

---

### 第 14 頁｜G5 資料保護與實際查核
- **角色權限矩陣（後端強制驗證，非僅隱藏按鈕）**：
  - `caregiver`（照護者）：可查詢儀表板、新增／暫停／刪除排程、修改溫溼度門檻、發送遠端解鎖。
  - `viewer`（家屬檢視者）：僅可查詢儀表板、歷史紀錄與稽核日誌；若直接透過 API（或點選前端「G5 越權 API 測試按鈕」）呼叫寫入／解鎖端點，後端 `require_caregiver()` 強制回傳 **HTTP 403** 並寫入 `audit_logs (status='denied')`。
  - `device`（ESP32-S3）：僅能憑 `X-Device-Token`（資料庫僅存 SHA-256 雜湊值）存取 `/api/device/*` 端點。
- **異常輸入與拒絕後資料完整實測**：由 `tests/test_security_rbac.py` 驗證 Viewer 越權呼叫後，原始排程筆數、門檻值與 `pending_command` 完全未被改動，且後續合法 Caregiver 操作仍可正常完成。
- **防密碼／金鑰／個資外洩查核**：
  - `.gitignore` 排除 `.env`、`config.h`、`*.db`、`*.log`；送審前執行 `git grep` 檢查不得含真實 Wi-Fi 密碼或金鑰。
  - `backend/logging_config.py` 內建 `redact_sensitive_text()` 正則遮罩，`test_logs_never_leak_passwords_or_tokens` 實測驗證錯誤密碼與 Token 不會落盤。
- **個資最小化原則**：系統不收集身分證字號、病歷號、住址或電話，僅保存去識別化帳號代稱與藥品提醒文字。

---

### 第 15 頁｜G6 系統紀錄與錯誤原因
- **重現錯誤實例**：使用 `scripts/simulate_esp32.py --scenario bad_sensor`（模擬拔除 DHT11 訊號線或感測器故障）送出異常高溫／濕度封包（`temperature=99.9, humidity=150.0`），後端即時回傳 `HTTP 422` 拒絕入庫。
- **系統紀錄實際摘錄（取自 `logs/mediguard.log`）**：
  ```json
  {"timestamp": "2026-12-01T08:33:23.339440+00:00", "level": "ERROR", "logger": "mediguard", "message": "Invalid telemetry packet from device=MEDIBOX-001: 溫度讀數 99.9°C 超出 DHT11 合理範圍 (0.0~50.0°C)", "actor": "MEDIBOX-001", "action": "telemetry_ingest", "error_code": "INVALID_SENSOR_DATA"}
  {"timestamp": "2026-12-01T08:33:23.340444+00:00", "level": "WARNING", "logger": "mediguard", "message": "HTTP POST /api/device/telemetry -> 422", "request_id": "54e3f706", "status": "422"}
  ```
- **其他可能原因與排除驗證**：可能為接線鬆脫、DHT11 上拉電阻異常或訊號干擾；經恢復正常數值並執行 `--scenario normal` 後，回傳 `HTTP 201` 正常入庫且資料庫未殘留錯誤讀數。
- **日誌邊界與隱私防護**：不記錄高頻唯讀查詢避免日誌膨脹，但必記錄登入失敗、權限拒絕（如 `RBAC denied for user=viewer_demo`）、資料異動與感測器錯誤；所有紀錄皆經 `redact_sensitive_text()` 過濾，經 `test_logs_never_leak_passwords_or_tokens` 確認不含密碼或 Token。

---

### 第 16 頁｜G7 整套流程與失敗情況驗證
- **完整主要流程驗證**：對照 `tests/test_e2e_workflows.py` 與實機展示，完整走完「照護者建排程 → 遠端解鎖 → ESP32 同步領取 → 正常／異常遙測 → 開盒＋確認鍵服藥 → 儀表板遵從率更新」，全數符合第 5 頁完成條件。
- **失敗與極端情境測試**：
  1. **斷線容錯**：拔除 Wi-Fi（或模擬器離線事件）→ ESP32 存入 `offlineQueue` 並顯示 `OFFL` → 恢復 Wi-Fi 後自動補傳 `offline_synced`。
  2. **重複送出**：同一 `event_uuid` 連續 POST 兩次 → 第二次回傳 `duplicate: true`，資料庫僅保留 1 筆。
  3. **併發／重複輪詢遠端解鎖**：連續兩次呼叫 `/api/device/sync/MEDIBOX-001` → 第一次取得 `UNLOCK` 並原子清除，第二次取得 `null`，避免舵機重複動作。
- **核對與分工**：自動化整合測試由 `pytest` 執行（模擬），並由兩位組員以真實手機瀏覽器＋實體 ESP32-S3 交叉操作核對。

---

## 四、個人頁（第 17–24 頁）與現場核對準備指引

> [!TIP]
> **初審現場核對重點**：評審委員可能會直接抽問程式細節或現場出小題目（例如：「如果把最高濕度改為 70% 要改哪裡？」「如果 Viewer 試圖刪除排程，哪一行程式擋住它？」）。請兩位組員務必親自看懂並能操作以下檔案：

- **組員 1（硬體與韌體）必熟檔案**：`firmware/mediguard_esp32s3/mediguard_esp32s3.ino`、`docs/HARDWARE_WIRING.md`、`scripts/simulate_esp32.py`。
  - **P1（第 17 頁）**：用自己的話說明「到點解鎖 → KY-018 開盒偵測 → 按鈕確認重鎖 → 斷線佇列補傳」的完整運作，以及為何用 LM2596S 獨立供電、為何選 GPIO 4 (ADC1) 避開 GPIO 33–37。
  - **P2（第 19 頁）**：列舉自己負責的硬體接線、韌體狀態機與實機測試成果，說明與組員 2 如何對齊 `/api/device/*` JSON 格式，並誠實區分 AI 協助草擬程式碼 vs 自己實機焊接、調校角度與驗證的部分。
  - **P3（第 21 頁）**：說明如何檢查 DHT11 壞封包防呆、如何查證 `config.h` 未進 GitHub，以及舉一個「調整 AI 建議」的實例（例如 AI 原先建議用 `delay()` 實作蜂鳴器，自己查證會卡住按鈕偵測，改採 `millis()` 非阻塞計時並實測確認）。
  - **P4（第 23 頁）**：寫一個實際修過的硬體問題（例如 SG90 轉動導致 ESP32 重開機／KY-018 光敏極性相反），說明排查順序、修正作法，以及修改後重測 OLED、DHT11、按鈕皆未受影響的回歸驗證結果。

- **組員 2（後端、資料庫與 Web App）必熟檔案**：`backend/main.py`、`backend/services/pillbox_logic.py`、`backend/auth.py`、`backend/database.py`、`frontend/app.js`、`tests/*.py`。
  - **P1（第 18 頁）**：用自己的話說明「照護者新增排程與遠端解鎖」從前端 fetch、Bearer Token 驗證、`require_caregiver()`、寫入 SQLite 到 ESP32 同步消費的完整路徑；若需求改為「支援多個藥盒」，說明需修改哪些 API 與前端選單。
  - **P2（第 20 頁）**：列舉自己負責的資料庫 ERD、FastAPI 權限設計、Web App 與 Pytest 測試，說明與組員 1 交接 API 規格與模擬器的合作過程，並清楚說明自己與 AI 的分工。
  - **P3（第 22 頁）**：說明如何以 `test_pillbox_logic.py` 與 `test_security_rbac.py` 驗證防重複服藥與 403 越權攔截、檢查 log 不含明文密碼，並舉一例說明如何審查並修改 AI 產出的驗證邏輯（例如加強大小寫不敏感的重複排程比對與 `NaN` 檢查）。
  - **P4（第 24 頁）**：可直接採用我們在本次端到端實測中**真實抓到並修正的 Bug**：「在瀏覽器實測 `bad_sensor` 送出 DHT11 壞封包後，雖然 `logs/mediguard.log` 有寫入錯誤，但前端 G6 稽核表格卻沒看到 `telemetry_ingest` 錯誤紀錄。排查 `backend/main.py` 與 `backend/database.py` 發現，在 `with get_db_connection()` 區塊內呼叫 `write_audit_log()` 後立刻 `raise HTTPException(422)`，觸發 `except Exception: conn.rollback()` 把剛剛寫入的錯誤稽核一併回滾。修正作法為在四處例外拋出點（`authenticate_device`、`login`、`create_schedule`、`ingest_telemetry`）先明確呼叫 `conn.commit()` 再拋出 HTTP 例外，同時不影響原有主資料表不寫入髒資料的保護。最後於 `test_e2e_workflows.py` 與 `test_security_rbac.py` 補上回歸測試並重跑全部 37 項 `pytest -v`，全數通過。」
