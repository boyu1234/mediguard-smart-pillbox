"""Generate 4 crisp, high-resolution technical diagrams for Pages 8-11 of the 115 MIS review document."""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_ZH = r"C:\Windows\Fonts\msjh.ttc"
FONT_ZH_BOLD = r"C:\Windows\Fonts\msjhbd.ttc"
FONT_KAI = r"C:\Windows\Fonts\kaiu.ttf"


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_ZH_BOLD if bold and Path(FONT_ZH_BOLD).exists() else FONT_ZH
    return ImageFont.truetype(path, size)


def draw_rounded_box(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int, int, int],
    fill: str,
    outline: str,
    radius: int = 16,
    width: int = 3,
) -> None:
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    lines: list[tuple[str, int, bool, str]],
    line_gap: int = 6,
) -> None:
    x1, y1, x2, y2 = box
    cx = (x1 + x2) / 2
    heights = []
    fonts = []
    for text, sz, bold, _ in lines:
        f = get_font(sz, bold)
        fonts.append(f)
        bbox = draw.textbbox((0, 0), text, font=f)
        heights.append(bbox[3] - bbox[1])
    total_h = sum(heights) + line_gap * max(0, len(lines) - 1)
    y = y1 + (y2 - y1 - total_h) / 2
    for (text, _, _, color), f, h in zip(lines, fonts, heights):
        bbox = draw.textbbox((0, 0), text, font=f)
        w = bbox[2] - bbox[0]
        draw.text((cx - w / 2, y - bbox[1]), text, font=f, fill=color)
        y += h + line_gap


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    p1: tuple[int, int],
    p2: tuple[int, int],
    color: str = "#334155",
    width: int = 4,
    both: bool = False,
) -> None:
    draw.line([p1, p2], fill=color, width=width)
    head_len = 16
    head_w = 10

    def head(a: tuple[int, int], b: tuple[int, int]):
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        p_left = (b[0] - head_len * math.cos(ang - 0.45), b[1] - head_len * math.sin(ang - 0.45))
        p_right = (b[0] - head_len * math.cos(ang + 0.45), b[1] - head_len * math.sin(ang + 0.45))
        draw.polygon([b, p_left, p_right], fill=color)

    head(p1, p2)
    if both:
        head(p2, p1)


def draw_label_pill(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    text: str,
    fill: str = "#ffffff",
    outline: str = "#94a3b8",
    text_color: str = "#0f172a",
    size: int = 20,
) -> None:
    f = get_font(size, True)
    bbox = draw.textbbox((0, 0), text, font=f)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    pad_x, pad_y = 14, 7
    box = (int(cx - w / 2 - pad_x), int(cy - h / 2 - pad_y), int(cx + w / 2 + pad_x), int(cy + h / 2 + pad_y))
    draw.rounded_rectangle(box, radius=10, fill=fill, outline=outline, width=2)
    draw.text((cx - w / 2, cy - h / 2 - bbox[1] / 2), text, font=f, fill=text_color)


# -------------------- FIG 1: System Architecture (Page 8) --------------------
def build_fig1_architecture() -> None:
    W, H = 2000, 1180
    img = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(img)

    # Title banner
    draw_centered_lines(d, (0, 16, W, 86), [
        ("藥安心 MediGuard 智慧藥盒系統架構圖（自開發模組 vs 外部服務與硬體）", 34, True, "#0f172a"),
    ])

    # Column 1: Client Layer
    draw_rounded_box(d, (40, 110, 520, 760), "#f0fdfa", "#0f766e", 20, 3)
    draw_centered_lines(d, (40, 120, 520, 172), [("使用者前端（自開發 Web App）", 25, True, "#115e59")])

    draw_rounded_box(d, (70, 190, 490, 360), "#ffffff", "#0d9488", 14, 2)
    draw_centered_lines(d, (70, 190, 490, 360), [
        ("主要照護者 (Caregiver)", 24, True, "#0f172a"),
        ("手機 4G/5G 或電腦瀏覽器", 20, False, "#475569"),
        ("滑動排程管理 / 門檻設定 / 遠端開關鎖", 19, False, "#0f766e"),
    ])

    draw_rounded_box(d, (70, 390, 490, 540), "#ffffff", "#6366f1", 14, 2)
    draw_centered_lines(d, (70, 390, 490, 540), [
        ("家屬檢視者 (Viewer 唯讀)", 24, True, "#312e81"),
        ("即時檢視溫溼度、開盒與遵從率", 20, False, "#475569"),
        ("寫入／解鎖遭後端 HTTP 403 攔截", 19, False, "#4338ca"),
    ])

    draw_rounded_box(d, (70, 570, 490, 730), "#fffbeb", "#d97706", 14, 2)
    draw_centered_lines(d, (70, 570, 490, 730), [
        ("外部通道：Cloudflare Tunnel", 23, True, "#92400e"),
        ("cloudflared (HTTPS / WSS 台北節點)", 19, False, "#78350f"),
        ("支援手機 4G/5G 跨網路零延遲連線", 19, False, "#b45309"),
    ])

    # Column 2: Backend Server Layer
    draw_rounded_box(d, (640, 110, 1360, 960), "#eff6ff", "#1d4ed8", 20, 3)
    draw_centered_lines(d, (640, 120, 1360, 172), [("後端應用伺服器（自開發 Python FastAPI）", 25, True, "#1e3a8a")])

    draw_rounded_box(d, (680, 190, 1320, 325), "#ffffff", "#2563eb", 14, 2)
    draw_centered_lines(d, (680, 190, 1320, 325), [
        ("REST API 與雙向 WebSocket Hub (main.py)", 24, True, "#0f172a"),
        ("/api/* 業務端點 ｜ /ws/dashboard ｜ /ws/device/{code}", 19, False, "#1d4ed8"),
        ("輕量 telemetry_tick (200B) ＋ 單調序號 seq 防跳針", 19, False, "#475569"),
    ])

    draw_rounded_box(d, (680, 355, 985, 525), "#ffffff", "#dc2626", 14, 2)
    draw_centered_lines(d, (680, 355, 985, 525), [
        ("資安與權限閘道 (auth.py)", 22, True, "#991b1b"),
        ("PBKDF2-SHA256 密碼雜湊", 19, False, "#475569"),
        ("HMAC-SHA256 Token", 19, False, "#475569"),
        ("後端強制 RBAC (G5)", 19, True, "#dc2626"),
    ])

    draw_rounded_box(d, (1015, 355, 1320, 525), "#ffffff", "#059669", 14, 2)
    draw_centered_lines(d, (1015, 355, 1320, 525), [
        ("核心商業邏輯", 22, True, "#065f46"),
        ("(pillbox_logic.py)", 19, False, "#047857"),
        ("防重複服藥視窗 / DHT11 過濾", 18, False, "#475569"),
        ("37 項 Pytest 單元驗證 (G2)", 18, True, "#059669"),
    ])

    draw_rounded_box(d, (680, 555, 1005, 745), "#fefce8", "#ca8a04", 14, 2)
    draw_centered_lines(d, (680, 555, 1005, 745), [
        ("SQLite 3 關聯式資料庫", 23, True, "#854d0e"),
        ("(database.py · 6 張正規化表)", 19, False, "#713f12"),
        ("外鍵約束 + event_uuid 冪等鍵", 18, False, "#475569"),
        ("data/mediguard.db", 18, False, "#a16207"),
    ])

    draw_rounded_box(d, (1035, 555, 1320, 745), "#fdf2f8", "#be185d", 14, 2)
    draw_centered_lines(d, (1035, 555, 1320, 745), [
        ("結構化系統紀錄", 22, True, "#9d174d"),
        ("(logging_config.py)", 19, False, "#be185d"),
        ("JSON 日誌＋敏感資訊遮罩", 18, False, "#475569"),
        ("logs/mediguard.log (G6)", 18, False, "#9d174d"),
    ])

    draw_rounded_box(d, (680, 775, 1320, 925), "#f1f5f9", "#475569", 14, 2)
    draw_centered_lines(d, (680, 775, 1320, 925), [
        ("外部執行套件與測試框架（requirements.txt 鎖定版本）", 21, True, "#1e293b"),
        ("FastAPI 0.115.6 ｜ Uvicorn 0.34.0 ｜ WebSockets 14.1", 18, False, "#475569"),
        ("Pydantic 2.10.4 ｜ Pytest 8.3.4 ｜ httpx 0.28.1", 18, False, "#475569"),
    ])

    # Column 3: Edge Hardware Layer (ESP32-S3)
    draw_rounded_box(d, (1480, 110, 1960, 960), "#fff7ed", "#ea580c", 20, 3)
    draw_centered_lines(d, (1480, 120, 1960, 172), [("邊緣硬體端（ESP32-S3 N16R8）", 25, True, "#9a3412")])

    draw_rounded_box(d, (1510, 190, 1930, 370), "#ffffff", "#ea580c", 14, 2)
    draw_centered_lines(d, (1510, 190, 1930, 370), [
        ("ESP32-S3-DevKitC-1 N16R8", 23, True, "#0f172a"),
        ("自開發韌體 (mediguard_esp32s3.ino)", 19, False, "#c2410c"),
        ("非阻塞 WebSocket 狀態機＋8次平滑濾波", 18, False, "#475569"),
        ("斷線 20 筆離線佇列 (offlineQueue)", 18, False, "#475569"),
    ])

    draw_rounded_box(d, (1510, 400, 1930, 620), "#ffffff", "#0284c7", 14, 2)
    draw_centered_lines(d, (1510, 400, 1930, 620), [
        ("感測器與實體輸入模組", 23, True, "#0369a1"),
        ("• DHT11 溫溼度 (GPIO 5)", 19, False, "#334155"),
        ("• KY-018 光敏開盒 (GPIO 4, ADC1)", 19, False, "#334155"),
        ("• 四腳按鈕 ×3 (GPIO 15/16/17)", 19, False, "#334155"),
    ])

    draw_rounded_box(d, (1510, 650, 1930, 865), "#ffffff", "#7c3aed", 14, 2)
    draw_centered_lines(d, (1510, 650, 1930, 865), [
        ("致動器與聲光顯示模組", 23, True, "#5b21b6"),
        ("• SG90 鎖扣舵機 (GPIO 10, 微秒50Hz)", 19, False, "#334155"),
        ("• LM2596S 獨立 5V 穩壓＋共地供電", 19, False, "#334155"),
        ("• 0.91吋 OLED (I2C GPIO 8/9)", 19, False, "#334155"),
        ("• KY-016 純三色 RGB ＋ KY-012 蜂鳴器", 19, False, "#334155"),
    ])

    # External NTP box bottom-right
    draw_rounded_box(d, (1510, 885, 1930, 945), "#f0fdf4", "#16a34a", 12, 2)
    draw_centered_lines(d, (1510, 885, 1930, 945), [("外部服務：NTP 校時 (pool.ntp.org)", 19, True, "#166534")])

    # Legend at bottom-left
    draw_rounded_box(d, (40, 810, 520, 960), "#f8fafc", "#94a3b8", 14, 2)
    draw_centered_lines(d, (40, 810, 520, 960), [
        ("圖例說明", 22, True, "#0f172a"),
        ("實線框：自開發軟體／韌體與實體硬體", 19, False, "#334155"),
        ("雙向箭頭：WebSocket 長連線＋REST API", 19, False, "#334155"),
        ("省略細節：LM2596S 電路與按鈕防彈跳實作", 18, False, "#64748b"),
    ])

    # Arrows
    draw_arrow(d, (520, 275), (640, 275), "#0f766e", 5, both=True)
    draw_label_pill(d, 580, 232, "HTTPS / WSS", "#f0fdfa", "#0f766e", "#0f766e", 18)
    draw_label_pill(d, 580, 315, "Bearer JWT", "#ffffff", "#94a3b8", "#334155", 17)

    draw_arrow(d, (1360, 275), (1480, 275), "#ea580c", 5, both=True)
    draw_label_pill(d, 1420, 232, "Wi-Fi WS", "#fff7ed", "#ea580c", "#c2410c", 18)
    draw_label_pill(d, 1420, 315, "Device Token", "#ffffff", "#94a3b8", "#334155", 16)

    # Internal backend arrows
    draw_arrow(d, (832, 325), (832, 355), "#2563eb", 3, both=True)
    draw_arrow(d, (1168, 325), (1168, 355), "#2563eb", 3, both=True)
    draw_arrow(d, (842, 525), (842, 555), "#ca8a04", 3, both=True)
    draw_arrow(d, (1177, 525), (1177, 555), "#be185d", 3, both=False)

    # Edge internal arrows
    draw_arrow(d, (1720, 400), (1720, 370), "#0284c7", 4, both=False)
    draw_arrow(d, (1720, 620), (1720, 650), "#7c3aed", 4, both=False)

    # Footer note inside canvas
    draw_centered_lines(d, (0, 1005, W, 1140), [
        ("圖 1：藥安心 MediGuard 三層式即時物聯網系統架構圖（對應初審文件 G3 第 8 頁）", 22, True, "#334155"),
    ])

    img.save(OUT_DIR / "fig1_system_architecture.png", dpi=(300, 300))


# -------------------- FIG 2: Data Flow Diagram (Page 9) --------------------
def build_fig2_dfd() -> None:
    W, H = 2000, 1180
    img = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(img)

    draw_centered_lines(d, (0, 16, W, 86), [
        ("主要操作資料流程圖：排程建立 → 到點開鎖 → 光敏＋按鍵雙重確認服藥", 32, True, "#0f172a"),
    ])

    # Row 1: Schedule creation & validation
    draw_rounded_box(d, (50, 130, 390, 290), "#f0fdfa", "#0f766e", 16, 3)
    draw_centered_lines(d, (50, 130, 390, 290), [
        ("1. 照護者輸入排程", 23, True, "#115e59"),
        ("藥品名、劑量、滑動時間", 19, False, "#334155"),
        ("POST /api/schedules", 18, False, "#0f766e"),
    ])

    draw_rounded_box(d, (470, 130, 870, 290), "#fef2f2", "#dc2626", 16, 3)
    draw_centered_lines(d, (470, 130, 870, 290), [
        ("2. 權限與輸入檢查點", 23, True, "#991b1b"),
        ("require_caregiver() [RBAC]", 19, True, "#dc2626"),
        ("validate_schedule_input()", 19, False, "#334155"),
    ])

    draw_rounded_box(d, (960, 130, 1360, 290), "#fefce8", "#ca8a04", 16, 3)
    draw_centered_lines(d, (960, 130, 1360, 290), [
        ("3. 寫入關聯資料庫", 23, True, "#854d0e"),
        ("INSERT medication_schedules", 19, False, "#334155"),
        ("INSERT audit_logs (success)", 19, False, "#713f12"),
    ])

    draw_rounded_box(d, (1450, 130, 1940, 290), "#fff7ed", "#ea580c", 16, 3)
    draw_centered_lines(d, (1450, 130, 1940, 290), [
        ("4. WebSocket 即時同步", 23, True, "#9a3412"),
        ("推送 config JSON 至 ESP32-S3", 19, False, "#334155"),
        ("本機快取排程＋到點自動解鎖 SG90", 19, False, "#c2410c"),
    ])

    # Failure branch from Step 2
    draw_rounded_box(d, (470, 365, 870, 495), "#fee2e2", "#b91c1c", 14, 2)
    draw_centered_lines(d, (470, 365, 870, 495), [
        ("檢查失敗回應（資料不異動）", 21, True, "#991b1b"),
        ("非照護者→403｜格式錯→422｜重複→409", 18, False, "#7f1d1d"),
        ("commit 寫入 audit_logs (denied/error)", 18, False, "#7f1d1d"),
    ])

    # Row 2: Medication taking & dual verification
    draw_rounded_box(d, (1450, 550, 1940, 725), "#eff6ff", "#2563eb", 16, 3)
    draw_centered_lines(d, (1450, 550, 1940, 725), [
        ("5. 實體雙重驗證服藥", 23, True, "#1e40af"),
        ("KY-018 光敏偵測開盒 (lid=1)", 19, False, "#334155"),
        ("按下鍵 1 確認服藥 (btn=1)", 19, False, "#334155"),
        ("SG90 立刻重鎖防止重複誤服！", 19, True, "#1d4ed8"),
    ])

    draw_rounded_box(d, (960, 550, 1360, 725), "#f5f3ff", "#7c3aed", 16, 3)
    draw_centered_lines(d, (960, 550, 1360, 725), [
        ("6. 網路狀態判斷與冪等保護", 22, True, "#5b21b6"),
        ("附唯一 event_uuid 上報後端", 19, False, "#334155"),
        ("後端驗證 X-Device-Token", 19, True, "#6d28d9"),
        ("重複 UUID 回傳 duplicate=true", 18, False, "#475569"),
    ])

    # Offline fallback box
    draw_rounded_box(d, (960, 800, 1360, 955), "#fffbeb", "#d97706", 14, 2)
    draw_centered_lines(d, (960, 800, 1360, 955), [
        ("斷網失敗保護（G7 容錯）", 21, True, "#92400e"),
        ("暫存 ESP32 offlineQueue (20筆)", 19, False, "#78350f"),
        ("OLED 顯示 OFFL / Q:1，復網自動補傳", 18, False, "#b45309"),
    ])

    draw_rounded_box(d, (470, 550, 870, 725), "#fefce8", "#ca8a04", 16, 3)
    draw_centered_lines(d, (470, 550, 870, 725), [
        ("7. 交易式入庫保存", 23, True, "#854d0e"),
        ("INSERT adherence_logs", 19, False, "#334155"),
        ("重算遵從率 calculate_adherence_rate()", 18, False, "#475569"),
        ("例外自動 conn.rollback() 保一致", 18, False, "#a16207"),
    ])

    draw_rounded_box(d, (50, 550, 390, 725), "#ecfdf5", "#059669", 16, 3)
    draw_centered_lines(d, (50, 550, 390, 725), [
        ("8. 手機／電腦即時顯示", 23, True, "#065f46"),
        ("WS 廣播 dashboard_update", 19, False, "#334155"),
        ("含單調 seq 序號防跳針", 19, False, "#047857"),
        ("顯示台灣時間 (UTC+8) 紀錄", 19, False, "#059669"),
    ])

    # Arrows
    draw_arrow(d, (390, 210), (470, 210), "#0f766e", 4)
    draw_arrow(d, (870, 210), (960, 210), "#16a34a", 4)
    draw_label_pill(d, 915, 172, "通過", "#ecfdf5", "#16a34a", "#15803d", 17)
    draw_arrow(d, (670, 290), (670, 365), "#dc2626", 4)
    draw_label_pill(d, 745, 328, "拒絕／異常", "#fef2f2", "#dc2626", "#991b1b", 17)
    draw_arrow(d, (1360, 210), (1450, 210), "#ea580c", 4)
    draw_arrow(d, (1695, 290), (1695, 550), "#2563eb", 4)
    draw_label_pill(d, 1695, 420, "抵達服藥視窗 → SG90 解鎖", "#eff6ff", "#2563eb", "#1e40af", 18)
    draw_arrow(d, (1450, 638), (1360, 638), "#7c3aed", 4)
    draw_arrow(d, (1160, 725), (1160, 800), "#d97706", 4, both=True)
    draw_label_pill(d, 1255, 762, "斷網暫存／復網補傳", "#fffbeb", "#d97706", "#92400e", 16)
    draw_arrow(d, (960, 638), (870, 638), "#ca8a04", 4)
    draw_arrow(d, (470, 638), (390, 638), "#059669", 4)

    draw_centered_lines(d, (0, 1020, W, 1140), [
        ("圖 2：主要任務資料流程圖（含權限檢查、異常回滾與斷線補傳路徑，對應初審文件 G3 第 9 頁）", 22, True, "#334155"),
    ])

    img.save(OUT_DIR / "fig2_data_flow.png", dpi=(300, 300))


# -------------------- FIG 3: ERD (Page 10) --------------------
def draw_erd_table(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    title: str,
    header_color: str,
    rows: list[tuple[str, str, str]],
) -> tuple[int, int, int, int]:
    header_h = 46
    row_h = 33
    h = header_h + len(rows) * row_h + 10
    draw.rounded_rectangle((x, y, x + w, y + h), radius=12, fill="#ffffff", outline=header_color, width=3)
    draw.rounded_rectangle((x, y, x + w, y + header_h), radius=12, fill=header_color, outline=header_color, width=1)
    draw.rectangle((x, y + header_h - 10, x + w, y + header_h), fill=header_color)

    f_title = get_font(22, True)
    tb = draw.textbbox((0, 0), title, font=f_title)
    draw.text((x + (w - (tb[2] - tb[0])) / 2, y + 10), title, font=f_title, fill="#ffffff")

    f_col = get_font(18, False)
    f_key = get_font(16, True)
    cy = y + header_h + 6
    for key_tag, col_name, col_type in rows:
        if key_tag:
            tag_bg = "#fef3c7" if key_tag == "PK" else ("#dbeafe" if key_tag == "FK" else "#dcfce7")
            tag_fg = "#92400e" if key_tag == "PK" else ("#1e40af" if key_tag == "FK" else "#166534")
            draw.rounded_rectangle((x + 10, cy + 2, x + 52, cy + 25), radius=5, fill=tag_bg)
            draw.text((x + 17, cy + 3), key_tag, font=f_key, fill=tag_fg)
        draw.text((x + 62, cy + 2), col_name, font=f_col, fill="#0f172a")
        tb2 = draw.textbbox((0, 0), col_type, font=f_col)
        draw.text((x + w - 14 - (tb2[2] - tb2[0]), cy + 2), col_type, font=f_col, fill="#64748b")
        cy += row_h
    return (x, y, x + w, y + h)


def build_fig3_erd() -> None:
    W, H = 2000, 1220
    img = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(img)

    draw_centered_lines(d, (0, 14, W, 78), [
        ("SQLite 關聯式資料庫實體關係圖 (ERD) — 6 張正規化資料表", 33, True, "#0f172a"),
    ])

    t_users = draw_erd_table(d, 50, 110, 520, "users（使用者帳號與角色）", "#0f766e", [
        ("PK", "id", "INTEGER"),
        ("UK", "username", "TEXT NOT NULL"),
        ("", "password_hash", "TEXT (PBKDF2)"),
        ("", "display_name", "TEXT"),
        ("", "role", "caregiver|viewer"),
        ("", "created_at", "TEXT (ISO)"),
    ])

    t_sched = draw_erd_table(d, 720, 110, 560, "medication_schedules（服藥排程）", "#2563eb", [
        ("PK", "id", "INTEGER"),
        ("FK", "device_id", "→ devices.id"),
        ("FK", "created_by", "→ users.id"),
        ("", "med_name / dosage", "TEXT"),
        ("", "scheduled_time", "TEXT (HH:MM)"),
        ("", "window_minutes", "INTEGER (5..180)"),
        ("", "is_active / created_at", "INT / TEXT"),
    ])

    t_adh = draw_erd_table(d, 1420, 110, 530, "adherence_logs（服藥與開盒紀錄）", "#7c3aed", [
        ("PK", "id", "INTEGER"),
        ("UK", "event_uuid", "TEXT (冪等鍵)"),
        ("FK", "device_id", "→ devices.id"),
        ("FK", "schedule_id", "→ schedules.id?"),
        ("", "event_type", "TEXT CHECK"),
        ("", "lid_opened / btn_conf", "INTEGER (0/1)"),
        ("", "recorded_at / synced_at", "TEXT"),
        ("", "note", "TEXT"),
    ])

    t_dev = draw_erd_table(d, 50, 530, 540, "devices（ESP32-S3 智慧藥盒裝置）", "#ea580c", [
        ("PK", "id", "INTEGER"),
        ("UK", "device_code", "TEXT (MEDIBOX)"),
        ("", "name", "TEXT"),
        ("", "api_token_hash", "TEXT (SHA-256)"),
        ("", "temp_max / humidity_max", "REAL (30/65)"),
        ("", "light_open_threshold", "INTEGER (1800)"),
        ("", "is_locked", "INTEGER (0/1)"),
        ("", "pending_command", "TEXT? (一次性)"),
        ("", "last_seen_at", "TEXT (ISO)"),
    ])

    t_env = draw_erd_table(d, 720, 580, 560, "environment_readings（環境遙測）", "#0284c7", [
        ("PK", "id", "INTEGER"),
        ("FK", "device_id", "→ devices.id"),
        ("", "temperature", "REAL (0..50°C)"),
        ("", "humidity", "REAL (20..90%)"),
        ("", "light_raw", "INTEGER (0..4095)"),
        ("", "lid_is_open", "INTEGER (0/1)"),
        ("", "alert_level", "normal|warn|crit"),
        ("", "recorded_at", "TEXT (ISO)"),
    ])

    t_audit = draw_erd_table(d, 1420, 580, 530, "audit_logs（系統稽核與錯誤紀錄）", "#be185d", [
        ("PK", "id", "INTEGER"),
        ("", "actor_type", "user|device|sys"),
        ("", "actor_id", "TEXT (無外鍵)"),
        ("", "action", "TEXT"),
        ("", "target", "TEXT"),
        ("", "status", "success|denied|err"),
        ("", "detail", "TEXT (遮罩後)"),
        ("", "created_at", "TEXT (ISO)"),
    ])

    # Relationships with 1:N labels
    # users (1) -> (N) medication_schedules
    draw_arrow(d, (570, 210), (720, 210), "#0f766e", 4)
    draw_label_pill(d, 645, 175, "1 : N (建立)", "#f0fdfa", "#0f766e", "#115e59", 17)

    # medication_schedules (1) -> (0..N) adherence_logs
    draw_arrow(d, (1280, 210), (1420, 210), "#2563eb", 4)
    draw_label_pill(d, 1350, 175, "1 : 0..N", "#eff6ff", "#2563eb", "#1e40af", 17)

    # devices (1) -> (N) medication_schedules
    d.line([(320, 530), (320, 445), (860, 445), (860, 398)], fill="#ea580c", width=4)
    draw_arrow(d, (860, 445), (860, 398), "#ea580c", 4)
    draw_label_pill(d, 600, 445, "devices (1) → (N) schedules", "#fff7ed", "#ea580c", "#9a3412", 17)

    # devices (1) -> (N) environment_readings
    draw_arrow(d, (590, 720), (720, 720), "#0284c7", 4)
    draw_label_pill(d, 655, 682, "1 : N", "#e0f2fe", "#0284c7", "#0369a1", 17)

    # devices (1) -> (N) adherence_logs (routed cleanly at y=500)
    d.line([(590, 555), (1355, 555), (1355, 340), (1420, 340)], fill="#7c3aed", width=4)
    draw_arrow(d, (1355, 340), (1420, 340), "#7c3aed", 4)
    draw_label_pill(d, 1140, 535, "devices (1) → (N) adherence_logs", "#f5f3ff", "#7c3aed", "#5b21b6", 17)

    # Independent audit note
    draw_rounded_box(d, (50, 960, 1950, 1085), "#f8fafc", "#94a3b8", 12, 2)
    draw_centered_lines(d, (50, 960, 1950, 1085), [
        ("完整性約束：啟用 PRAGMA foreign_keys = ON；adherence_logs.event_uuid 設為 UNIQUE 防止斷線重複補傳；", 20, True, "#1e293b"),
        ("audit_logs 刻意不綁外鍵，以確保「未知帳號登入失敗」或「排程刪除後」仍能完整保留稽核軌跡（省略欄位索引細節）。", 20, False, "#475569"),
    ])

    draw_centered_lines(d, (0, 1110, W, 1190), [
        ("圖 3：MediGuard 關聯式資料庫實體關係圖 ERD（對應初審文件 G3 第 10 頁）", 22, True, "#334155"),
    ])

    img.save(OUT_DIR / "fig3_erd.png", dpi=(300, 300))


# -------------------- FIG 4: External Dependencies & Access Scope (Page 11) --------------------
def build_fig4_dependencies() -> None:
    W, H = 2000, 960
    img = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(img)

    draw_centered_lines(d, (0, 16, W, 80), [
        ("外部依賴項目、資料存取邊界與故障降級保護圖", 33, True, "#0f172a"),
    ])

    # Center Core App
    draw_rounded_box(d, (720, 310, 1280, 620), "#eff6ff", "#1d4ed8", 20, 4)
    draw_centered_lines(d, (720, 310, 1280, 620), [
        ("MediGuard 核心系統（自開發）", 26, True, "#1e3a8a"),
        ("FastAPI 後端 ＋ ESP32-S3 韌體", 21, False, "#1d4ed8"),
        ("──────────────────────", 18, False, "#93c5fd"),
        ("所有外部進出點皆經權限與輸入驗證：", 19, True, "#0f172a"),
        ("• 使用者端：Bearer JWT + require_caregiver()", 18, False, "#334155"),
        ("• 裝置端：X-Device-Token (SHA-256 雜湊比對)", 18, False, "#334155"),
        ("• 感測輸入：DHT11/ADC 物理範圍過濾", 18, False, "#334155"),
    ])

    # 4 External Dependencies around center
    boxes = [
        ((50, 115, 580, 390), "#fefce8", "#ca8a04", [
            ("1. SQLite 3 嵌入式資料庫", 23, True, "#854d0e"),
            ("讀寫範圍：6 張表（本機單檔 .db）", 19, False, "#334155"),
            ("保護機制：外鍵啟用、參數化查詢防 SQLi", 18, False, "#475569"),
            ("故障處理：交易例外自動 rollback()", 18, True, "#a16207"),
        ]),
        ((50, 520, 580, 795), "#fffbeb", "#d97706", [
            ("2. Cloudflare Tunnel (cloudflared)", 23, True, "#92400e"),
            ("讀寫範圍：僅 HTTPS/WSS 加密通道轉發", 19, False, "#334155"),
            ("保護機制：不儲存帳號與資料庫內容", 18, False, "#475569"),
            ("故障處理：自動降級改用區網 IP 連線", 18, True, "#b45309"),
        ]),
        ((1420, 115, 1950, 390), "#f0fdf4", "#16a34a", [
            ("3. NTP 校時伺服器 (pool.ntp.org)", 23, True, "#166534"),
            ("讀寫範圍：唯讀時間封包（不傳任何個資）", 19, False, "#334155"),
            ("保護機制：單向 UDP 123 取得 UTC+8", 18, False, "#475569"),
            ("故障處理：本機持續運作並於復網自動重校", 18, True, "#15803d"),
        ]),
        ((1420, 520, 1950, 795), "#fdf2f8", "#be185d", [
            ("4. 第三方套件與硬體感測程式庫", 23, True, "#9d174d"),
            ("FastAPI / Uvicorn / WebSockets / Pytest", 18, False, "#334155"),
            ("Adafruit SSD1306 / DHT / ArduinoJson", 18, False, "#334155"),
            ("故障處理：版本鎖定；DHT 壞值攔截、OLED 逾時保護", 18, True, "#be185d"),
        ]),
    ]

    for rect, fill, out, lines in boxes:
        draw_rounded_box(d, rect, fill, out, 16, 3)
        draw_centered_lines(d, rect, lines)

    draw_arrow(d, (580, 260), (720, 390), "#ca8a04", 4, both=True)
    draw_arrow(d, (580, 650), (720, 535), "#d97706", 4, both=True)
    draw_arrow(d, (1280, 390), (1420, 260), "#16a34a", 4, both=True)
    draw_arrow(d, (1280, 535), (1420, 650), "#be185d", 4, both=True)

    draw_centered_lines(d, (0, 845, W, 930), [
        ("圖 4：外部依賴與資料讀寫存取範圍圖（對應初審文件 G3 第 11 頁）", 22, True, "#334155"),
    ])

    img.save(OUT_DIR / "fig4_external_dependencies.png", dpi=(300, 300))


if __name__ == "__main__":
    build_fig1_architecture()
    build_fig2_dfd()
    build_fig3_erd()
    build_fig4_dependencies()
    print("Generated 4 diagrams in:", OUT_DIR)
