#pragma once

// ============================================================================
// MediGuard ESP32-S3 本機設定檔範本（請複製為 config.h 後填入實際參數）
// 注意：config.h 已加入 .gitignore，切勿將 Wi-Fi 密碼或 Token 上傳至 GitHub（G4 / G5）
// ============================================================================

// 1. Wi-Fi 連線資訊（2.4GHz）
#define WIFI_SSID        "YOUR_WIFI_SSID"
#define WIFI_PASSWORD    "YOUR_WIFI_PASSWORD"

// 2. MediGuard FastAPI 後端位址（改成執行後端電腦的區域網路 IP）
#define API_BASE_URL     "http://192.168.1.100:8000"

// 3. 裝置識別碼與驗證金鑰（須與後端 .env 的 SEED_DEVICE_CODE / SEED_DEVICE_TOKEN 一致）
#define DEVICE_CODE      "MEDIBOX-001"
#define DEVICE_TOKEN     "demo-device-token-replace-in-prod"

// 4. 時區設定（台灣 UTC+8 = 28800 秒）
#define GMT_OFFSET_SEC   28800
#define DAYLIGHT_OFFSET  0

// 5. 擴充零件開關：是否已接上 DS3231 RTC 即時時鐘模組（共用 I2C GPIO 8/9）
// 即使設為 1，若開機偵測不到 DS3231，程式也會自動降級使用 NTP/本地計時而不當機
#define ENABLE_DS3231_RTC 1

// 6. KY-018 光敏模組極性設定
// 多數 KY-018 在照光（開盒）時類比值下降；若你的模組照光時數值上升請改為 1
#define KY018_HIGH_MEANS_BRIGHT 0
