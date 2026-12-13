/**
 * MediGuard 藥安心 — ESP32-S3-DevKitC-1 N16R8 智慧藥盒韌體（WebSocket 0 延遲即時版）
 * ----------------------------------------------------------------------------
 * 硬體清單：
 *   - ESP32-S3-DevKitC-1 N16R8（避開 OPI PSRAM 專用腳位 GPIO 33-37）
 *   - 0.91" I2C OLED (SSD1306 128x32)         -> SDA=GPIO8, SCL=GPIO9
 *   - [選配擴充] DS3231 RTC 時鐘模組 (I2C)     -> 與 OLED 共用 GPIO8 / GPIO9
 *   - KY-018 光敏電阻模組 (ADC1, 與 Wi-Fi 相容)-> AO=GPIO4
 *   - DHT11 溫溼度感測模組                     -> DATA=GPIO5
 *   - SG90 180度舵機（純微秒精準 50Hz PWM）    -> PWM=GPIO10
 *   - KY-012 蜂鳴器模組                        -> S=GPIO11
 *   - KY-016 RGB LED 模組（純紅/綠/藍三色）    -> R=GPIO12, G=GPIO13, B=GPIO14
 *   - 四腳按鈕 1（確認已服藥）                 -> GPIO15 (INPUT_PULLUP)
 *   - 四腳按鈕 2（靜音／切換 OLED 畫面）       -> GPIO16 (INPUT_PULLUP)
 *   - 四腳按鈕 3（手動開鎖／上鎖切換）         -> GPIO17 (INPUT_PULLUP)
 * ----------------------------------------------------------------------------
 */

#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <WebSocketsClient.h>
#include <Wire.h>
#include <time.h>
#include <math.h>
#include <ArduinoJson.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <DHT.h>

#include "config.h"

#if ENABLE_DS3231_RTC
  #include <RTClib.h>
  RTC_DS3231 rtc;
  bool rtcAvailable = false;
#endif

// ---------------- 安全 GPIO 腳位定義（ESP32-S3 N16R8 專用） ----------------
constexpr int PIN_LDR_AO      = 4;   // ADC1_CH3
constexpr int PIN_DHT11       = 5;
constexpr int PIN_I2C_SDA     = 8;
constexpr int PIN_I2C_SCL     = 9;
constexpr int PIN_SERVO_SG90  = 10;
constexpr int PIN_BUZZER      = 11;
constexpr int PIN_RGB_R       = 12;
constexpr int PIN_RGB_G       = 13;
constexpr int PIN_RGB_B       = 14;
constexpr int PIN_BTN_CONFIRM = 15;
constexpr int PIN_BTN_MUTE    = 16;
constexpr int PIN_BTN_MANUAL  = 17;

// ---------------- 硬體與即時推播常數 ----------------
constexpr int SCREEN_WIDTH  = 128;
constexpr int SCREEN_HEIGHT = 32;

constexpr int SERVO_LOCK_ANGLE   = 15;
constexpr int SERVO_UNLOCK_ANGLE = 105;

constexpr unsigned long WS_MIN_PUSH_MS        = 100;   // 感測器異動最短 100ms 立即推播（0 秒感延遲！）
constexpr unsigned long TELEMETRY_HEARTBEAT_MS = 5000; // 例行心跳：每 5 秒同步一次
constexpr unsigned long DHT_READ_INTERVAL_MS  = 1000;  // DHT11 每 1 秒讀取一次（硬體極限）
constexpr unsigned long OLED_REFRESH_MS       = 250;
constexpr unsigned long DEBOUNCE_MS           = 50;

// ---------------- 物件實例 ----------------
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);
DHT dht(PIN_DHT11, DHT11);
WebSocketsClient webSocket;

// ---------------- 排程與離線事件佇列結構 ----------------
struct ScheduleItem {
  int id;
  char medName[40];
  int hour;
  int minute;
  int windowMinutes;
  bool takenToday;
};

struct PendingEvent {
  char eventUuid[40];
  int scheduleId;
  char eventType[20];
  bool lidOpened;
  bool buttonConfirmed;
  char recordedAt[28];
  char note[64];
};

constexpr int MAX_SCHEDULES = 8;
constexpr int MAX_OFFLINE_EVENTS = 20;

ScheduleItem schedules[MAX_SCHEDULES];
int scheduleCount = 0;

PendingEvent offlineQueue[MAX_OFFLINE_EVENTS];
int offlineCount = 0;

// ---------------- 系統執行狀態 ----------------
float tempMaxThreshold = 30.0f;
float humidityMaxThreshold = 65.0f;
int lightOpenThreshold = 1800;

float lastTemp = NAN;
float lastHumidity = NAN;
int lastLightNormalized = 0;
bool lidIsOpen = false;
bool isLocked = true;

// 上次推播快照（異動偵測用）
float lastSentTemp = NAN;
float lastSentHumidity = NAN;
int lastSentLight = -9999;
bool lastSentLid = false;
bool lastSentLocked = true;
bool hasSentOnce = false;

bool alertActive = false;
bool alertCritical = false;
bool buzzerMuted = false;
bool oledReady = false;
bool wsConnected = false;

// 非阻塞遠端指令佇列（由 onWebSocketEvent 設定，在 loop() 安全執行，絕不在回呼內阻塞！）
enum RemoteCmd : uint8_t { CMD_NONE = 0, CMD_UNLOCK = 1, CMD_LOCK = 2 };
volatile RemoteCmd pendingWsCommand = CMD_NONE;
volatile bool wsJustConnectedFlag = false;

int activeDoseIndex = -1;
bool lidOpenedDuringDose = false;
int lastCheckedDay = -1;
int oledPage = 0;

unsigned long lastTelemetryMs = 0;
unsigned long lastDhtReadMs = 0;
unsigned long lastOledMs = 0;
unsigned long lastStatusPrintMs = 0;
unsigned long lastBuzzToggleMs = 0;
unsigned long lastWifiRetryMs = 0;
bool buzzPinState = false;

struct ButtonState {
  int pin;
  bool lastReading;
  bool stableState;
  unsigned long lastChangeMs;
};

ButtonState btnConfirm = {PIN_BTN_CONFIRM, HIGH, HIGH, 0};
ButtonState btnMute    = {PIN_BTN_MUTE, HIGH, HIGH, 0};
ButtonState btnManual  = {PIN_BTN_MANUAL, HIGH, HIGH, 0};

// 前置宣告
void pushTelemetryNow(bool force);
void enqueueOrSendEvent(int scheduleId, const char *eventType, bool lidOpened, bool btnConf, const char *note);
void flushOfflineQueue();
void reevaluateEnvAlerts();
void updateIndicators();

// ---------------- 工具函式 ----------------

void setRgb(bool r, bool g, bool b) {
  digitalWrite(PIN_RGB_R, r ? HIGH : LOW);
  digitalWrite(PIN_RGB_G, g ? HIGH : LOW);
  digitalWrite(PIN_RGB_B, b ? HIGH : LOW);
}

void beepShort(int ms = 100) {
  if (buzzerMuted) return;
  digitalWrite(PIN_BUZZER, HIGH);
  delay(ms);
  digitalWrite(PIN_BUZZER, LOW);
}

void moveServoAngle(int angle) {
  int targetAngle = constrain(angle, 0, 180);
  // 標準 SG90 純微秒 50Hz 脈波（22 個週期 × 20ms = 440ms 快速精準到位，不卡住 WebSocket！）
  uint32_t pulseUs = 600 + ((uint32_t)targetAngle * 1800UL) / 180UL;
  pinMode(PIN_SERVO_SG90, OUTPUT);
  for (int i = 0; i < 22; i++) {
    digitalWrite(PIN_SERVO_SG90, HIGH);
    delayMicroseconds(pulseUs);
    digitalWrite(PIN_SERVO_SG90, LOW);
    delayMicroseconds(20000 - pulseUs);
  }
  Serial.printf("[SERVO] angle=%d pulseUs=%lu\n", targetAngle, (unsigned long)pulseUs);
  Serial.flush();
}

void moveServoLock(bool lockBox) {
  isLocked = lockBox;
  int targetAngle = lockBox ? SERVO_LOCK_ANGLE : SERVO_UNLOCK_ANGLE;
  Serial.printf("[SERVO] Target -> %s\n", lockBox ? "LOCKED" : "UNLOCKED");
  moveServoAngle(targetAngle);
  updateIndicators();
  pushTelemetryNow(true); // 鎖定狀態變更立刻毫秒級推送至網頁！
}

bool getCurrentDateTime(int &year, int &month, int &day, int &hour, int &minute, int &second) {
#if ENABLE_DS3231_RTC
  if (rtcAvailable) {
    DateTime now = rtc.now();
    year = now.year(); month = now.month(); day = now.day();
    hour = now.hour(); minute = now.minute(); second = now.second();
    return true;
  }
#endif
  struct tm timeinfo;
  if (getLocalTime(&timeinfo, 5)) {
    year = timeinfo.tm_year + 1900;
    month = timeinfo.tm_mon + 1;
    day = timeinfo.tm_mday;
    hour = timeinfo.tm_hour;
    minute = timeinfo.tm_min;
    second = timeinfo.tm_sec;
    return true;
  }
  return false;
}

void formatIsoTimestamp(char *buf, size_t len) {
  int y, mo, d, h, mi, s;
  if (getCurrentDateTime(y, mo, d, h, mi, s)) {
    snprintf(buf, len, "%04d-%02d-%02dT%02d:%02d:%02d+08:00", y, mo, d, h, mi, s);
  } else {
    snprintf(buf, len, "1970-01-01T00:00:%02luZ", (millis() / 1000) % 60);
  }
}

void generateEventUuid(char *buf, size_t len) {
  uint32_t r1 = esp_random();
  uint32_t r2 = esp_random();
  snprintf(buf, len, "esp32-%08lx-%08lx-%06lx",
           (unsigned long)r1, (unsigned long)r2, (unsigned long)(millis() & 0xFFFFFF));
}

bool readButtonPressed(ButtonState &btn) {
  bool reading = digitalRead(btn.pin);
  if (reading != btn.lastReading) {
    btn.lastChangeMs = millis();
    btn.lastReading = reading;
  }
  if ((millis() - btn.lastChangeMs) > DEBOUNCE_MS) {
    if (reading != btn.stableState) {
      btn.stableState = reading;
      if (btn.stableState == LOW) {
        return true;
      }
    }
  }
  return false;
}

// ---------------- 解析 API_BASE_URL 為 WebSocket Host / Port ----------------

void parseApiBaseUrl(String &hostOut, uint16_t &portOut) {
  String url = String(API_BASE_URL);
  url.replace("http://", "");
  url.replace("https://", "");
  int slashIdx = url.indexOf('/');
  if (slashIdx >= 0) url = url.substring(0, slashIdx);
  int colonIdx = url.indexOf(':');
  if (colonIdx >= 0) {
    hostOut = url.substring(0, colonIdx);
    portOut = (uint16_t)url.substring(colonIdx + 1).toInt();
  } else {
    hostOut = url;
    portOut = 80;
  }
}

// ---------------- WebSocket 即時雙向同步 ----------------

void applyServerConfigJson(JsonDocument &doc) {
  if (doc["thresholds"].is<JsonObject>()) {
    tempMaxThreshold = doc["thresholds"]["temp_max"] | tempMaxThreshold;
    humidityMaxThreshold = doc["thresholds"]["humidity_max"] | humidityMaxThreshold;
    lightOpenThreshold = doc["thresholds"]["light_open_threshold"] | lightOpenThreshold;
    reevaluateEnvAlerts();
    updateIndicators();
  }

  if (doc["schedules"].is<JsonArray>()) {
    JsonArray arr = doc["schedules"].as<JsonArray>();
    ScheduleItem nextSched[MAX_SCHEDULES];
    int nextCount = 0;
    for (JsonObject obj : arr) {
      if (nextCount >= MAX_SCHEDULES) break;
      int id = obj["id"] | 0;
      const char *name = obj["med_name"] | "藥品";
      const char *hhmm = obj["scheduled_time"] | "08:00";
      int win = obj["window_minutes"] | 30;

      int h = 0, m = 0;
      if (sscanf(hhmm, "%d:%d", &h, &m) == 2) {
        nextSched[nextCount].id = id;
        strlcpy(nextSched[nextCount].medName, name, sizeof(nextSched[nextCount].medName));
        nextSched[nextCount].hour = h;
        nextSched[nextCount].minute = m;
        nextSched[nextCount].windowMinutes = win;
        nextSched[nextCount].takenToday = false;
        for (int old = 0; old < scheduleCount; old++) {
          if (schedules[old].id == id) {
            nextSched[nextCount].takenToday = schedules[old].takenToday;
            break;
          }
        }
        nextCount++;
      }
    }
    memcpy(schedules, nextSched, sizeof(schedules));
    scheduleCount = nextCount;
    Serial.printf("[WS-SYNC] Active schedules=%d (T<=%.1f H<=%.0f L>=%d)\n",
                  scheduleCount, tempMaxThreshold, humidityMaxThreshold, lightOpenThreshold);
  }

  const char *cmd = doc["command"];
  if (cmd && strcmp(cmd, "UNLOCK") == 0) {
    pendingWsCommand = CMD_UNLOCK;
  } else if (cmd && strcmp(cmd, "LOCK") == 0) {
    pendingWsCommand = CMD_LOCK;
  }
}

void onWebSocketEvent(WStype_t type, uint8_t *payload, size_t length) {
  switch (type) {
    case WStype_CONNECTED:
      wsConnected = true;
      wsJustConnectedFlag = true;
      Serial.println("[WS] Connected! 0-delay real-time sync active.");
      break;

    case WStype_DISCONNECTED:
      if (wsConnected) {
        Serial.println("[WS] Disconnected, will auto-reconnect...");
      }
      wsConnected = false;
      break;

    case WStype_TEXT: {
      JsonDocument doc;
      DeserializationError err = deserializeJson(doc, payload, length);
      if (!err) {
        const char *msgType = doc["type"] | "";
        if (strcmp(msgType, "cmd") == 0) {
          const char *cmd = doc["command"] | "";
          if (strcmp(cmd, "UNLOCK") == 0) pendingWsCommand = CMD_UNLOCK;
          else if (strcmp(cmd, "LOCK") == 0) pendingWsCommand = CMD_LOCK;
        } else if (strcmp(msgType, "config") == 0) {
          applyServerConfigJson(doc);
        } else if (strcmp(msgType, "event_ack") == 0) {
          Serial.printf("[WS] Event ACK %s\n", doc["event_uuid"] | "");
        }
      }
      break;
    }

    default:
      break;
  }
}

void processPendingWsTasks() {
  if (wsJustConnectedFlag) {
    wsJustConnectedFlag = false;
    hasSentOnce = false;
    flushOfflineQueue();
    pushTelemetryNow(true);
  }
  if (pendingWsCommand != CMD_NONE) {
    RemoteCmd cmd = pendingWsCommand;
    pendingWsCommand = CMD_NONE;
    if (cmd == CMD_UNLOCK) {
      Serial.println("[WS-CMD] Executing instant UNLOCK!");
      beepShort(80);
      moveServoLock(false);
      enqueueOrSendEvent(0, "manual_unlock", lidIsOpen, false, "照護者 WebSocket 即時遠端解鎖完成");
    } else if (cmd == CMD_LOCK) {
      Serial.println("[WS-CMD] Executing instant LOCK!");
      beepShort(60);
      moveServoLock(true);
    }
  }
}

bool sendEventViaWsOrHttp(const PendingEvent &ev) {
  if (wsConnected) {
    JsonDocument doc;
    doc["type"] = "event";
    doc["event_uuid"] = ev.eventUuid;
    doc["device_code"] = DEVICE_CODE;
    if (ev.scheduleId > 0) doc["schedule_id"] = ev.scheduleId;
    else doc["schedule_id"] = nullptr;
    doc["event_type"] = ev.eventType;
    doc["lid_opened_confirmed"] = ev.lidOpened;
    doc["button_confirmed"] = ev.buttonConfirmed;
    doc["recorded_at"] = ev.recordedAt;
    doc["note"] = ev.note;

    String body;
    serializeJson(doc, body);
    if (webSocket.sendTXT(body)) {
      Serial.printf("[WS] Event pushed instantly (%s)\n", ev.eventUuid);
      return true;
    }
  }

  // Fallback to REST HTTP when WS not up yet
  if (WiFi.status() != WL_CONNECTED) return false;
  HTTPClient http;
  http.begin(String(API_BASE_URL) + "/api/device/events");
  http.setTimeout(4000);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Token", DEVICE_TOKEN);

  JsonDocument doc;
  doc["event_uuid"] = ev.eventUuid;
  doc["device_code"] = DEVICE_CODE;
  if (ev.scheduleId > 0) doc["schedule_id"] = ev.scheduleId;
  else doc["schedule_id"] = nullptr;
  doc["event_type"] = ev.eventType;
  doc["lid_opened_confirmed"] = ev.lidOpened;
  doc["button_confirmed"] = ev.buttonConfirmed;
  doc["recorded_at"] = ev.recordedAt;
  doc["note"] = ev.note;

  String body;
  serializeJson(doc, body);
  int httpCode = http.POST(body);
  http.end();
  return (httpCode >= 200 && httpCode < 300);
}

void enqueueOrSendEvent(int scheduleId, const char *eventType, bool lidOpened, bool btnConf, const char *note) {
  PendingEvent ev;
  generateEventUuid(ev.eventUuid, sizeof(ev.eventUuid));
  ev.scheduleId = scheduleId;
  strlcpy(ev.eventType, eventType, sizeof(ev.eventType));
  ev.lidOpened = lidOpened;
  ev.buttonConfirmed = btnConf;
  formatIsoTimestamp(ev.recordedAt, sizeof(ev.recordedAt));
  strlcpy(ev.note, note, sizeof(ev.note));

  if (sendEventViaWsOrHttp(ev)) return;

  if (offlineCount < MAX_OFFLINE_EVENTS) {
    if (strcmp(ev.eventType, "scheduled_taken") == 0) {
      strlcpy(ev.eventType, "offline_synced", sizeof(ev.eventType));
    }
    offlineQueue[offlineCount++] = ev;
    Serial.printf("[OFFLINE] Queued event %s (queue=%d)\n", ev.eventUuid, offlineCount);
  }
}

void flushOfflineQueue() {
  if (offlineCount == 0 || (!wsConnected && WiFi.status() != WL_CONNECTED)) return;
  int remaining = 0;
  for (int i = 0; i < offlineCount; i++) {
    if (!sendEventViaWsOrHttp(offlineQueue[i])) {
      offlineQueue[remaining++] = offlineQueue[i];
    }
  }
  offlineCount = remaining;
}

void pushTelemetryNow(bool force) {
  if (isnan(lastTemp) || isnan(lastHumidity)) return;
  if (!wsConnected) return;
  unsigned long now = millis();
  if (!force && (now - lastTelemetryMs < WS_MIN_PUSH_MS)) return;

  JsonDocument doc;
  doc["type"] = "telemetry";
  doc["temperature"] = lastTemp;
  doc["humidity"] = lastHumidity;
  doc["light_raw"] = lastLightNormalized;
  doc["is_locked"] = isLocked;

  String body;
  serializeJson(doc, body);
  if (webSocket.sendTXT(body)) {
    lastTelemetryMs = now;
    lastSentTemp = lastTemp;
    lastSentHumidity = lastHumidity;
    lastSentLight = lastLightNormalized;
    lastSentLid = lidIsOpen;
    lastSentLocked = isLocked;
    hasSentOnce = true;
  }
}

bool sensorStateChangedSignificantly() {
  if (isnan(lastTemp) || isnan(lastHumidity)) return false;
  if (!hasSentOnce) return true;
  if (lidIsOpen != lastSentLid) return true;
  if (isLocked != lastSentLocked) return true;
  if (fabsf(lastTemp - lastSentTemp) >= 0.2f) return true;
  if (fabsf(lastHumidity - lastSentHumidity) >= 1.0f) return true;
  if (abs(lastLightNormalized - lastSentLight) >= 120) return true;
  return false;
}

// ---------------- 感測器、排程與純三色狀態燈 ----------------

void reevaluateEnvAlerts() {
  if (isnan(lastTemp) || isnan(lastHumidity)) return;
  alertCritical = (lastTemp >= tempMaxThreshold + 5.0f) || (lastHumidity >= humidityMaxThreshold + 15.0f);
  alertActive = alertCritical || (lastTemp > tempMaxThreshold) || (lastHumidity > humidityMaxThreshold);
}

void readSensors() {
  unsigned long now = millis();
  if (now - lastDhtReadMs >= DHT_READ_INTERVAL_MS) {
    lastDhtReadMs = now;
    float t = dht.readTemperature();
    float h = dht.readHumidity();
    if (!isnan(t) && !isnan(h) && t >= 0.0f && t <= 50.0f && h >= 20.0f && h <= 90.0f) {
      lastTemp = t;
      lastHumidity = h;
      reevaluateEnvAlerts();
    }
  }

  // 8 次平均平滑濾波，消除光敏電阻雜訊抖動（同時維持開蓋瞬間 0 延遲反應）
  long adcSum = 0;
  for (int i = 0; i < 8; i++) {
    adcSum += analogRead(PIN_LDR_AO);
  }
  int rawAdc = (int)(adcSum / 8);
#if KY018_HIGH_MEANS_BRIGHT
  lastLightNormalized = rawAdc;
#else
  lastLightNormalized = 4095 - rawAdc;
#endif

  bool prevLid = lidIsOpen;
  lidIsOpen = (lastLightNormalized >= lightOpenThreshold);

  if (lidIsOpen && activeDoseIndex >= 0) {
    lidOpenedDuringDose = true;
  }

  if (lidIsOpen && !prevLid && isLocked) {
    Serial.println("[TAMPER] Lid opened while locked!");
    enqueueOrSendEvent(0, "tamper_open", true, false, "上鎖期間偵測到盒蓋光線異常");
  }
}

void evaluateSchedules() {
  int y, mo, d, h, mi, s;
  if (!getCurrentDateTime(y, mo, d, h, mi, s)) return;

  if (lastCheckedDay != -1 && lastCheckedDay != d) {
    for (int i = 0; i < scheduleCount; i++) schedules[i].takenToday = false;
    activeDoseIndex = -1;
  }
  lastCheckedDay = d;

  int nowMin = h * 60 + mi;
  int matched = -1;
  for (int i = 0; i < scheduleCount; i++) {
    if (schedules[i].takenToday) continue;
    int schedMin = schedules[i].hour * 60 + schedules[i].minute;
    int diff = nowMin - schedMin;
    if (diff >= -10 && diff <= schedules[i].windowMinutes) {
      matched = i;
      break;
    }
  }

  if (matched >= 0 && activeDoseIndex != matched) {
    activeDoseIndex = matched;
    lidOpenedDuringDose = false;
    buzzerMuted = false;
    moveServoLock(false);
    Serial.printf("[DOSE] Window opened for %s\n", schedules[matched].medName);
  } else if (matched == -1 && activeDoseIndex >= 0) {
    ScheduleItem &missed = schedules[activeDoseIndex];
    if (!missed.takenToday) {
      enqueueOrSendEvent(missed.id, "missed", lidOpenedDuringDose, false, "服藥視窗結束未確認");
    }
    activeDoseIndex = -1;
    moveServoLock(true);
  }
}

void updateIndicators() {
  // RGB LED 純三色邏輯（僅顯示純紅、純藍、純綠，不混色）
  if (alertCritical) {
    setRgb(true, false, false);   // 純紅：嚴重過熱／嚴重潮濕
  } else if (activeDoseIndex >= 0 || !isLocked) {
    setRgb(false, false, true);   // 純藍：開鎖／待服藥中
  } else if (alertActive || WiFi.status() != WL_CONNECTED) {
    setRgb(true, false, false);   // 純紅：溫溼度偏高或 Wi-Fi 離線
  } else {
    setRgb(false, true, false);   // 純綠：正常待命
  }

  bool needBuzz = !buzzerMuted && (alertCritical || activeDoseIndex >= 0);
  if (needBuzz) {
    unsigned long interval = alertCritical ? 250 : 1200;
    if (millis() - lastBuzzToggleMs >= interval) {
      lastBuzzToggleMs = millis();
      buzzPinState = !buzzPinState;
      digitalWrite(PIN_BUZZER, buzzPinState ? HIGH : LOW);
    }
  } else if (buzzPinState) {
    buzzPinState = false;
    digitalWrite(PIN_BUZZER, LOW);
  }
}

void updateOled() {
  if (!oledReady) return;
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);

  int y, mo, d, h, mi, s;
  bool hasTime = getCurrentDateTime(y, mo, d, h, mi, s);
  const char *netTag = wsConnected ? "LIVE" : (WiFi.status() == WL_CONNECTED ? "WiFi" : "OFFL");

  if (oledPage == 0) {
    if (hasTime) {
      display.printf("%02d:%02d %s %s\n", h, mi, netTag, isLocked ? "LOCK" : "OPEN");
    } else {
      display.printf("--:-- %s %s\n", netTag, isLocked ? "LOCK" : "OPEN");
    }
    display.printf("T:%.1fC H:%.0f%% %s\n",
                   isnan(lastTemp) ? 0.0f : lastTemp,
                   isnan(lastHumidity) ? 0.0f : lastHumidity,
                   alertCritical ? "CRIT!" : (alertActive ? "WARN" : "OK"));
    if (activeDoseIndex >= 0) {
      display.printf("TAKE MED! Lid:%s\n", lidIsOpen ? "OPEN" : "WAIT");
    } else {
      display.printf("Lid:%s Q:%d\n", lidIsOpen ? "OPEN" : "SHUT", offlineCount);
    }
  } else {
    display.println("MediGuard S3 LIVE");
    display.printf("LDR:%d Thr:%d\n", lastLightNormalized, lightOpenThreshold);
    display.printf("Sched:%d Mute:%s\n", scheduleCount, buzzerMuted ? "Y" : "N");
  }
  display.display();
}

void handleButtons() {
  if (readButtonPressed(btnConfirm)) {
    beepShort(80);
    if (activeDoseIndex >= 0) {
      ScheduleItem &item = schedules[activeDoseIndex];
      item.takenToday = true;
      bool confirmedOpen = lidOpenedDuringDose || lidIsOpen;
      enqueueOrSendEvent(
        item.id,
        "scheduled_taken",
        confirmedOpen,
        true,
        confirmedOpen ? "開盒與按鈕雙重確認服藥" : "僅按確認鍵（未偵測到開盒光線變化）"
      );
      activeDoseIndex = -1;
      moveServoLock(true);
    } else {
      Serial.println("[BTN] Confirm pressed outside dose window");
    }
  }

  if (readButtonPressed(btnMute)) {
    if (alertCritical || activeDoseIndex >= 0) {
      buzzerMuted = !buzzerMuted;
      Serial.printf("[BTN] Buzzer muted=%d\n", buzzerMuted);
    } else {
      oledPage = (oledPage + 1) % 2;
    }
  }

  if (readButtonPressed(btnManual)) {
    beepShort(100);
    moveServoLock(!isLocked);
    if (!isLocked) {
      enqueueOrSendEvent(0, "manual_unlock", lidIsOpen, true, "機身緊急按鈕手動開鎖");
    }
  }
}

void handleSerialCommands() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 'u' || c == 'U') {
      moveServoLock(false);
    } else if (c == 'l' || c == 'L') {
      moveServoLock(true);
    } else if (c == 's' || c == 'S') {
      moveServoAngle(30);
      moveServoAngle(90);
      moveServoAngle(150);
      moveServoAngle(SERVO_LOCK_ANGLE);
    } else if (c == 'b' || c == 'B') {
      Serial.printf("[BTN_RAW] GPIO15=%d GPIO16=%d GPIO17=%d\n",
                    digitalRead(PIN_BTN_CONFIRM),
                    digitalRead(PIN_BTN_MUTE),
                    digitalRead(PIN_BTN_MANUAL));
    }
  }
}

// ---------------- Arduino Setup & Loop ----------------

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("\n=== MediGuard ESP32-S3 Booting (WebSocket Real-Time) ===");
  Serial.flush();

  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_RGB_R, OUTPUT);
  pinMode(PIN_RGB_G, OUTPUT);
  pinMode(PIN_RGB_B, OUTPUT);
  pinMode(PIN_BTN_CONFIRM, INPUT_PULLUP);
  pinMode(PIN_BTN_MUTE, INPUT_PULLUP);
  pinMode(PIN_BTN_MANUAL, INPUT_PULLUP);
  analogReadResolution(12);

  setRgb(false, false, true); // 開機純藍燈
  Serial.println("[BOOT 1/5] GPIO & RGB OK");

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setTimeOut(100);
  uint8_t detectedOledAddr = 0;
  for (uint8_t addr = 0x3C; addr <= 0x3D; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      detectedOledAddr = addr;
      break;
    }
  }
  if (detectedOledAddr != 0 && display.begin(SSD1306_SWITCHCAPVCC, detectedOledAddr)) {
    oledReady = true;
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 0);
    display.println("MediGuard S3 LIVE");
    display.println("Connecting WiFi...");
    display.display();
    Serial.printf("[BOOT 2/5] OLED OK (0x%02X)\n", detectedOledAddr);
  } else {
    Serial.println("[OLED] Not detected");
  }

#if ENABLE_DS3231_RTC
  rtcAvailable = rtc.begin();
#endif

  dht.begin();
  Serial.println("[BOOT 3/5] DHT11 OK");

  moveServoAngle(SERVO_UNLOCK_ANGLE);
  moveServoAngle(SERVO_LOCK_ANGLE);
  isLocked = true;
  Serial.println("[BOOT 4/5] SG90 Servo OK");

  Serial.printf("[BOOT 5/5] Connecting WiFi SSID=%s ...\n", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false); // 關閉 Wi-Fi 省電休眠，確保 WebSocket 零延遲！
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  unsigned long wifiStart = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - wifiStart < 8000) {
    delay(250);
    Serial.print(".");
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("\n[WiFi] Connected IP=%s\n", WiFi.localIP().toString().c_str());
    configTime(GMT_OFFSET_SEC, DAYLIGHT_OFFSET, "pool.ntp.org", "time.google.com");

    String wsHost;
    uint16_t wsPort = 8000;
    parseApiBaseUrl(wsHost, wsPort);
    String wsPath = String("/ws/device/") + DEVICE_CODE + "?token=" + DEVICE_TOKEN;
    Serial.printf("[WS] Connecting ws://%s:%u/ws/device/%s ...\n", wsHost.c_str(), wsPort, DEVICE_CODE);
    webSocket.begin(wsHost, wsPort, wsPath);
    webSocket.onEvent(onWebSocketEvent);
    webSocket.setReconnectInterval(2000);
    webSocket.enableHeartbeat(30000, 10000, 3);
  } else {
    Serial.println("\n[WiFi] Offline mode started");
  }
  Serial.flush();
}

void loop() {
  webSocket.loop();
  processPendingWsTasks();
  handleSerialCommands();
  handleButtons();
  readSensors();
  evaluateSchedules();
  updateIndicators();

  unsigned long now = millis();
  if (now - lastOledMs >= OLED_REFRESH_MS) {
    lastOledMs = now;
    updateOled();
  }

  // 感測器一有異動立刻透過 WebSocket 毫秒級推送（每 100ms 上限），外加 5 秒例行心跳
  if (wsConnected) {
    bool heartbeatDue = (now - lastTelemetryMs >= TELEMETRY_HEARTBEAT_MS);
    bool instantChangeDue = (now - lastTelemetryMs >= WS_MIN_PUSH_MS) && sensorStateChangedSignificantly();
    if (heartbeatDue || instantChangeDue) {
      pushTelemetryNow(heartbeatDue);
    }
  } else if (WiFi.status() != WL_CONNECTED && (now - lastWifiRetryMs >= 10000)) {
    lastWifiRetryMs = now;
    WiFi.reconnect();
  }

  if (now - lastStatusPrintMs >= 4000) {
    lastStatusPrintMs = now;
    Serial.printf("[STATUS] T=%.1fC H=%.0f%% LDR=%d Lid=%s Lock=%s WS=%s\n",
                  isnan(lastTemp) ? -1.0f : lastTemp,
                  isnan(lastHumidity) ? -1.0f : lastHumidity,
                  lastLightNormalized,
                  lidIsOpen ? "OPEN" : "SHUT",
                  isLocked ? "LOCK" : "OPEN",
                  wsConnected ? "LIVE" : "DOWN");
  }
}
