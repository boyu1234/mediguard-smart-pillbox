const STATE = {
  token: localStorage.getItem("mediguard_token") || "",
  user: null,
  deviceCode: "MEDIBOX-001",
  ws: null,
  reconnectTimer: null,
  pingTimer: null,
  thresholdsInitialized: false,
  lastSeq: 0,
};

const $ = (id) => document.getElementById(id);

function showToast(message, type = "info") {
  const el = $("toast");
  el.textContent = message;
  el.className = `toast ${type}`;
  el.classList.remove("hidden");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => el.classList.add("hidden"), 5000);
}

function setLiveBadge(connected, deviceWsOnline = false) {
  const badge = $("live-sync-badge");
  if (!badge) return;
  if (connected) {
    badge.style.background = "#dcfce7";
    badge.style.color = "#166534";
    badge.innerHTML = `<span class="live-dot"></span>${deviceWsOnline ? "WebSocket 0 延遲連線中" : "網頁即時連線中"}`;
  } else {
    badge.style.background = "#fef3c7";
    badge.style.color = "#92400e";
    badge.innerHTML = `<span class="live-dot" style="background:#d97706"></span>重新連線中...`;
  }
}

async function apiRequest(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (STATE.token) {
    headers["Authorization"] = `Bearer ${STATE.token}`;
  }
  const resp = await fetch(path, { ...options, headers });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const err = new Error(data.detail || `HTTP ${resp.status}`);
    err.status = resp.status;
    throw err;
  }
  return data;
}

function formatTime(iso) {
  if (!iso) return "--";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) {
    return iso.replace("T", " ").slice(0, 19);
  }
  const parts = new Intl.DateTimeFormat("zh-TW", {
    timeZone: "Asia/Taipei",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).formatToParts(d);
  const get = (t) => parts.find((p) => p.type === t)?.value || "00";
  return `${get("year")}-${get("month")}-${get("day")} ${get("hour")}:${get("minute")}:${get("second")}`;
}

function translateEventType(type) {
  const map = {
    scheduled_taken: ["準時服藥", "ok"],
    offline_synced: ["離線補傳服藥", "ok"],
    manual_unlock: ["遠端／手動解鎖", "warn"],
    missed: ["逾期未服藥", "err"],
    tamper_open: ["非排程異常開盒", "err"],
  };
  return map[type] || [type, "neutral"];
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function applyRoleUI(role) {
  const isCaregiver = role === "caregiver";
  const badge = $("user-badge");
  badge.textContent = `${STATE.user.display_name} (${isCaregiver ? "主要照護者" : "唯讀檢視者"})`;
  badge.className = `role-badge ${isCaregiver ? "" : "viewer"}`;

  $("btn-remote-unlock").disabled = !isCaregiver;
  $("btn-remote-lock").disabled = !isCaregiver;
  $("btn-add-schedule").disabled = !isCaregiver;
  $("btn-save-thresholds").disabled = !isCaregiver;
  $("viewer-hint").classList.toggle("hidden", isCaregiver);
}

function applyDashboardSnapshot(data, fromPush = false) {
  STATE.user = data.user;
  applyRoleUI(data.user.role);

  const dev = data.device;
  const env = data.latest_environment;
  const sum = data.summary;

  setLiveBadge(STATE.ws && STATE.ws.readyState === WebSocket.OPEN, Boolean(dev.ws_online));

  $("device-title").textContent = `${dev.name} (${dev.device_code})${dev.ws_online ? " · 實機即時連線" : ""}`;
  $("kpi-lock").textContent = dev.is_locked ? "已上鎖" : "已解鎖";
  $("kpi-last-seen").textContent = dev.last_seen_at
    ? `最後同步：${formatTime(dev.last_seen_at)}`
    : "等待 ESP32-S3 回報";

  $("kpi-temp").textContent = env ? `${Number(env.temperature).toFixed(1)} °C` : "-- °C";
  $("kpi-temp-limit").textContent = `警戒上限：${dev.temp_max} °C`;
  $("kpi-humidity").textContent = env ? `${Number(env.humidity).toFixed(1)} %` : "-- %";
  $("kpi-humidity-limit").textContent = `警戒上限：${dev.humidity_max} %`;
  $("kpi-lid").textContent = env ? (env.lid_is_open ? "盒蓋已開啟" : "盒蓋關閉") : "--";
  $("kpi-light-raw").textContent = env
    ? `ADC: ${env.light_raw} (門檻 ${dev.light_open_threshold})`
    : `門檻：${dev.light_open_threshold}`;

  $("kpi-adherence").textContent = `${sum.adherence_rate}%`;
  $("kpi-adherence-detail").textContent = `已服藥 ${sum.taken_count} 次 / 漏服 ${sum.missed_count} 次`;

  const banner = $("env-alert-banner");
  if (env && env.alert_level !== "normal") {
    banner.className = `alert-banner ${env.alert_level}`;
    banner.textContent =
      env.alert_level === "critical"
        ? `嚴重環境警示：藥盒目前 ${env.temperature}°C / 濕度 ${env.humidity}%，恐導致藥品變質，請立即檢查！`
        : `環境偏高提醒：藥盒目前 ${env.temperature}°C / 濕度 ${env.humidity}%，已超過設定門檻。`;
  } else {
    banner.className = "alert-banner hidden";
  }

  const activeId = document.activeElement ? document.activeElement.id : "";
  const editingThresholds = ["th-temp", "th-hum", "th-light"].includes(activeId);
  if (!STATE.thresholdsInitialized || (!fromPush && !editingThresholds)) {
    $("th-temp").value = dev.temp_max;
    $("th-hum").value = dev.humidity_max;
    $("th-light").value = dev.light_open_threshold;
    STATE.thresholdsInitialized = true;
  }

  renderSchedules(data.schedules, data.user.role === "caregiver");
  renderAdherence(data.adherence_logs);
  if (Array.isArray(data.environment_history)) {
    renderEnvHistory(data.environment_history);
  }
  if (Array.isArray(data.audit_logs)) {
    renderAuditLogs(data.audit_logs);
  }
}

function renderSchedules(schedules, isCaregiver) {
  const list = $("schedule-list");
  if (!schedules.length) {
    list.innerHTML = `<p class="hint-text">尚未建立服藥排程。</p>`;
    return;
  }
  list.innerHTML = schedules
    .map(
      (s) => `
      <div class="schedule-item ${s.is_active ? "" : "inactive"}">
        <div class="sched-time">${escapeHtml(s.scheduled_time)}</div>
        <div class="sched-info">
          <div class="sched-name">${escapeHtml(s.med_name)}（${escapeHtml(s.dosage)}）</div>
          <div class="sched-meta">允許開鎖視窗：${s.window_minutes} 分鐘｜狀態：${s.is_active ? "啟用中" : "已暫停"}</div>
        </div>
        <div class="sched-actions">
          <button class="btn btn-outline btn-sm" ${isCaregiver ? "" : "disabled"}
            onclick="toggleSchedule(${s.id}, ${s.is_active ? "false" : "true"})">
            ${s.is_active ? "暫停" : "啟用"}
          </button>
          <button class="btn btn-danger btn-sm" ${isCaregiver ? "" : "disabled"}
            onclick="deleteSchedule(${s.id})">刪除</button>
        </div>
      </div>`
    )
    .join("");
}

function renderAdherence(logs) {
  const tbody = $("adherence-tbody");
  if (!logs.length) {
    tbody.innerHTML = `<tr><td colspan="6">尚無服藥或開盒事件紀錄。</td></tr>`;
    return;
  }
  tbody.innerHTML = logs
    .map((r) => {
      const [label, cls] = translateEventType(r.event_type);
      return `
        <tr>
          <td>${escapeHtml(formatTime(r.recorded_at))}</td>
          <td><span class="pill ${cls}">${escapeHtml(label)}</span></td>
          <td>${escapeHtml(r.med_name || "一般／手動事件")}</td>
          <td>${r.lid_opened_confirmed ? "已確認開蓋" : "未偵測"}</td>
          <td>${r.button_confirmed ? "已按確認鍵" : "未按鍵"}</td>
          <td>${escapeHtml(r.note || r.event_uuid)}</td>
        </tr>`;
    })
    .join("");
}

function renderEnvHistory(envRows) {
  const envBody = $("env-tbody");
  envBody.innerHTML = envRows.length
    ? envRows
        .map((e) => {
          const cls = e.alert_level === "critical" ? "err" : e.alert_level === "warning" ? "warn" : "ok";
          return `
            <tr>
              <td>${escapeHtml(formatTime(e.recorded_at))}</td>
              <td>${Number(e.temperature).toFixed(1)}</td>
              <td>${Number(e.humidity).toFixed(1)}</td>
              <td>${e.light_raw}</td>
              <td>${e.lid_is_open ? "開啟" : "關閉"}</td>
              <td><span class="pill ${cls}">${escapeHtml(e.alert_level)}</span></td>
            </tr>`;
        })
        .join("")
    : `<tr><td colspan="6">尚無環境感測紀錄。</td></tr>`;
}

function renderAuditLogs(auditRows) {
  const auditBody = $("audit-tbody");
  auditBody.innerHTML = auditRows.length
    ? auditRows
        .map((a) => {
          const cls = a.status === "success" ? "ok" : a.status === "denied" ? "warn" : "err";
          return `
            <tr>
              <td>${escapeHtml(formatTime(a.created_at))}</td>
              <td>${escapeHtml(a.actor_type)}</td>
              <td>${escapeHtml(a.actor_id)}</td>
              <td>${escapeHtml(a.action)}</td>
              <td><span class="pill ${cls}">${escapeHtml(a.status)}</span></td>
              <td>${escapeHtml(a.detail)}</td>
            </tr>`;
        })
        .join("")
    : `<tr><td colspan="6">尚無系統紀錄。</td></tr>`;
}

async function loadDashboardManual() {
  try {
    const [dash, envRows, auditRows] = await Promise.all([
      apiRequest(`/api/dashboard?device_code=${STATE.deviceCode}`),
      apiRequest(`/api/environment/history?device_code=${STATE.deviceCode}&limit=30`),
      apiRequest(`/api/audit-logs?limit=40`),
    ]);
    applyDashboardSnapshot({ ...dash, environment_history: envRows, audit_logs: auditRows }, false);
  } catch (err) {
    if (err.status === 401) {
      logout();
    } else {
      showToast(`載入失敗：${err.message}`, "error");
    }
  }
}

function disconnectWebSocket() {
  clearTimeout(STATE.reconnectTimer);
  clearInterval(STATE.pingTimer);
  if (STATE.ws) {
    try {
      STATE.ws.onclose = null;
      STATE.ws.close();
    } catch {}
    STATE.ws = null;
  }
}

function applyTelemetryTick(msg) {
  setLiveBadge(STATE.ws && STATE.ws.readyState === WebSocket.OPEN, Boolean(msg.ws_online));
  $("kpi-lock").textContent = msg.is_locked ? "已上鎖" : "已解鎖";
  if (msg.last_seen_at) {
    $("kpi-last-seen").textContent = `最後同步：${formatTime(msg.last_seen_at)}`;
  }
  const env = msg.environment;
  if (!env) return;

  $("kpi-temp").textContent = `${Number(env.temperature).toFixed(1)} °C`;
  $("kpi-temp-limit").textContent = `警戒上限：${msg.temp_max} °C`;
  $("kpi-humidity").textContent = `${Number(env.humidity).toFixed(1)} %`;
  $("kpi-humidity-limit").textContent = `警戒上限：${msg.humidity_max} %`;
  $("kpi-lid").textContent = env.lid_is_open ? "盒蓋已開啟" : "盒蓋關閉";
  $("kpi-light-raw").textContent = `ADC: ${env.light_raw} (門檻 ${msg.light_open_threshold})`;

  const banner = $("env-alert-banner");
  if (env.alert_level !== "normal") {
    banner.className = `alert-banner ${env.alert_level}`;
    banner.textContent =
      env.alert_level === "critical"
        ? `嚴重環境警示：藥盒目前 ${env.temperature}°C / 濕度 ${env.humidity}%，恐導致藥品變質，請立即檢查！`
        : `環境偏高提醒：藥盒目前 ${env.temperature}°C / 濕度 ${env.humidity}%，已超過設定門檻。`;
  } else {
    banner.className = "alert-banner hidden";
  }
}

function connectWebSocket() {
  disconnectWebSocket();
  if (!STATE.token) return;
  STATE.lastSeq = 0;

  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const url = `${proto}//${location.host}/ws/dashboard?token=${encodeURIComponent(STATE.token)}&device_code=${encodeURIComponent(STATE.deviceCode)}`;
  const ws = new WebSocket(url);
  STATE.ws = ws;

  ws.onopen = () => {
    setLiveBadge(true, false);
    STATE.pingTimer = setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send("ping");
      }
    }, 20000);
  };

  ws.onmessage = (event) => {
    try {
      const msg = JSON.parse(event.data);
      if (typeof msg.seq === "number") {
        if (msg.seq <= STATE.lastSeq) return; // 嚴格單調序號：絕不跳針或倒退！
        STATE.lastSeq = msg.seq;
      }
      if (msg.type === "telemetry_tick") {
        applyTelemetryTick(msg);
      } else if (msg.type === "dashboard_update" && msg.data) {
        applyDashboardSnapshot(msg.data, true);
      }
    } catch {}
  };

  ws.onclose = (ev) => {
    clearInterval(STATE.pingTimer);
    if (ev.code === 1008) {
      logout();
      return;
    }
    setLiveBadge(false);
    if (STATE.token) {
      STATE.reconnectTimer = setTimeout(connectWebSocket, 1500);
    }
  };

  ws.onerror = () => {
    setLiveBadge(false);
  };
}

window.toggleSchedule = async (id, isActive) => {
  try {
    await apiRequest(`/api/schedules/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: isActive }),
    });
    showToast("排程狀態已即時同步至 ESP32-S3");
  } catch (err) {
    showToast(err.message, "error");
  }
};

window.deleteSchedule = async (id) => {
  try {
    await apiRequest(`/api/schedules/${id}`, { method: "DELETE" });
    showToast("排程已刪除並即時同步");
  } catch (err) {
    showToast(err.message, "error");
  }
};

function showDashboard() {
  $("login-section").classList.add("hidden");
  $("dashboard-section").classList.remove("hidden");
  STATE.thresholdsInitialized = false;
  connectWebSocket();
}

function logout() {
  disconnectWebSocket();
  STATE.token = "";
  STATE.user = null;
  STATE.thresholdsInitialized = false;
  localStorage.removeItem("mediguard_token");
  $("dashboard-section").classList.add("hidden");
  $("login-section").classList.remove("hidden");
}

// Event Listeners
$("fill-caregiver").addEventListener("click", () => {
  $("username").value = "caregiver_demo";
  $("password").value = "CaregiverDemo!2026";
});

$("fill-viewer").addEventListener("click", () => {
  $("username").value = "viewer_demo";
  $("password").value = "ViewerDemo!2026";
});

$("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("login-error").classList.add("hidden");
  try {
    const res = await apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        username: $("username").value.trim(),
        password: $("password").value,
      }),
    });
    STATE.token = res.access_token;
    STATE.user = res.user;
    localStorage.setItem("mediguard_token", STATE.token);
    showDashboard();
  } catch (err) {
    $("login-error").textContent = err.message;
    $("login-error").classList.remove("hidden");
  }
});

$("btn-logout").addEventListener("click", logout);
$("btn-refresh").addEventListener("click", loadDashboardManual);

// 滑動服藥時間選擇器（小時/分鐘滑桿 ＋ 手機原生時間滾輪 雙向同步）
function pad2(n) {
  return String(Number(n) || 0).padStart(2, "0");
}

function setTimePickerValue(hour, minute) {
  const h = Math.max(0, Math.min(23, Number(hour) || 0));
  const m = Math.max(0, Math.min(59, Number(minute) || 0));
  const hhmm = `${pad2(h)}:${pad2(m)}`;
  $("med-hour-slider").value = h;
  $("med-min-slider").value = m;
  $("med-hour-val").textContent = pad2(h);
  $("med-min-val").textContent = pad2(m);
  $("med-time-display").textContent = hhmm;
  $("med-time").value = hhmm;
}

$("med-hour-slider").addEventListener("input", () => {
  setTimePickerValue($("med-hour-slider").value, $("med-min-slider").value);
});

$("med-min-slider").addEventListener("input", () => {
  setTimePickerValue($("med-hour-slider").value, $("med-min-slider").value);
});

$("med-time").addEventListener("input", () => {
  const val = $("med-time").value || "08:30";
  const [h, m] = val.split(":");
  if (h !== undefined && m !== undefined) {
    setTimePickerValue(h, m);
  }
});

$("btn-time-plus-x").addEventListener("click", () => {
  const mins = Math.max(1, Math.min(180, Number($("quick-offset-mins").value) || 2));
  $("quick-offset-mins").value = mins;
  const now = new Date(Date.now() + mins * 60 * 1000);
  setTimePickerValue(now.getHours(), now.getMinutes());
});

setTimePickerValue(8, 30);

$("schedule-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await apiRequest("/api/schedules", {
      method: "POST",
      body: JSON.stringify({
        device_code: STATE.deviceCode,
        med_name: $("med-name").value,
        dosage: $("med-dosage").value,
        scheduled_time: $("med-time").value,
        window_minutes: Number($("med-window").value),
      }),
    });
    $("med-name").value = "";
    $("med-dosage").value = "";
    showToast("已新增服藥排程並即時推送至 ESP32-S3");
  } catch (err) {
    showToast(`新增失敗：${err.message}`, "error");
  }
});

$("threshold-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await apiRequest(`/api/devices/${STATE.deviceCode}/thresholds`, {
      method: "PUT",
      body: JSON.stringify({
        temp_max: Number($("th-temp").value),
        humidity_max: Number($("th-hum").value),
        light_open_threshold: Number($("th-light").value),
      }),
    });
    showToast("環境門檻已即時同步至 ESP32-S3（燈號立即更新）");
  } catch (err) {
    showToast(`儲存失敗：${err.message}`, "error");
  }
});

async function sendRemoteUnlock(reason) {
  try {
    await apiRequest(`/api/devices/${STATE.deviceCode}/remote-unlock`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    });
    showToast("已即時推送遠端解鎖指令至 ESP32-S3 SG90！");
  } catch (err) {
    showToast(`後端拒絕（HTTP ${err.status || "ERR"}）：${err.message}`, "error");
  }
}

async function sendRemoteLock(reason) {
  try {
    await apiRequest(`/api/devices/${STATE.deviceCode}/remote-lock`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    });
    showToast("已即時推送遠端上鎖指令至 ESP32-S3 SG90！");
  } catch (err) {
    showToast(`後端拒絕（HTTP ${err.status || "ERR"}）：${err.message}`, "error");
  }
}

$("btn-remote-unlock").addEventListener("click", () => sendRemoteUnlock("caregiver_dashboard_unlock"));
$("btn-remote-lock").addEventListener("click", () => sendRemoteLock("caregiver_dashboard_lock"));
$("btn-rbac-probe").addEventListener("click", () => sendRemoteUnlock("g5_rbac_direct_api_probe"));

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const target = btn.dataset.tab;
    ["adherence", "environment", "audit"].forEach((name) => {
      $(`tab-${name}`).classList.toggle("hidden", name !== target);
    });
  });
});

if (STATE.token) {
  showDashboard();
}
