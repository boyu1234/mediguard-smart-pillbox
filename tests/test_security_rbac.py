"""G5 & G6 Security, RBAC, and Log Redaction Verification Tests."""
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.logging_config import redact_sensitive_text


def test_unauthenticated_requests_rejected(client: TestClient):
    resp = client.get("/api/dashboard")
    assert resp.status_code == 401


def test_viewer_can_read_but_cannot_mutate_data(
    client: TestClient,
    caregiver_headers: dict[str, str],
    viewer_headers: dict[str, str],
):
    # 1. Viewer 可以正常讀取儀表板與排程
    dash = client.get("/api/dashboard", headers=viewer_headers)
    assert dash.status_code == 200
    original_schedules = dash.json()["schedules"]
    original_temp_max = dash.json()["device"]["temp_max"]

    # 2. Viewer 嘗試新增排程 -> 必須遭後端 HTTP 403 攔截
    create_resp = client.post(
        "/api/schedules",
        headers=viewer_headers,
        json={
            "device_code": "MEDIBOX-001",
            "med_name": "未授權新增藥品",
            "dosage": "1 顆",
            "scheduled_time": "15:00",
            "window_minutes": 30,
        },
    )
    assert create_resp.status_code == 403

    # 3. Viewer 嘗試修改環境門檻與遠端解鎖 -> 必須遭 HTTP 403 攔截
    th_resp = client.put(
        "/api/devices/MEDIBOX-001/thresholds",
        headers=viewer_headers,
        json={"temp_max": 40.0, "humidity_max": 80.0, "light_open_threshold": 2000},
    )
    assert th_resp.status_code == 403

    unlock_resp = client.post(
        "/api/devices/MEDIBOX-001/remote-unlock",
        headers=viewer_headers,
        json={"reason": "unauthorized_attempt"},
    )
    assert unlock_resp.status_code == 403

    # 4. 驗證被拒絕後，原始資料庫完全沒有被改動（G5 核心要求）
    after = client.get("/api/dashboard", headers=caregiver_headers).json()
    assert len(after["schedules"]) == len(original_schedules)
    assert after["device"]["temp_max"] == original_temp_max
    assert after["device"]["pending_command"] is None

    # 5. 驗證稽核紀錄確實留下 denied 紀錄
    audits = client.get("/api/audit-logs", headers=caregiver_headers).json()
    denied_actions = [a for a in audits if a["status"] == "denied" and a["actor_id"] == "viewer_demo"]
    assert len(denied_actions) >= 3

    # 6. 驗證合法照護者操作仍可正常完成
    ok_resp = client.post(
        "/api/schedules",
        headers=caregiver_headers,
        json={
            "device_code": "MEDIBOX-001",
            "med_name": "晚間維生素 D",
            "dosage": "1 顆",
            "scheduled_time": "21:30",
            "window_minutes": 30,
        },
    )
    assert ok_resp.status_code == 201


def test_device_token_authentication_enforced(client: TestClient):
    # 無 Token -> 401
    r1 = client.get("/api/device/sync/MEDIBOX-001")
    assert r1.status_code == 401

    # 錯誤 Token -> 401
    r2 = client.get("/api/device/sync/MEDIBOX-001", headers={"X-Device-Token": "wrong-token"})
    assert r2.status_code == 401


def test_logs_never_leak_passwords_or_tokens(
    client: TestClient,
    caregiver_headers: dict[str, str],
    test_settings: Settings,
):
    secret_pw = "SuperSecretWrongPass!999"
    resp = client.post("/api/auth/login", json={"username": "caregiver_demo", "password": secret_pw})
    assert resp.status_code == 401

    # 檢查實體 log 檔案不得出現密碼明文
    log_text = test_settings.log_file.read_text(encoding="utf-8")
    assert secret_pw not in log_text

    # 檢查 audit_logs 確實持久化登入失敗紀錄且不含密碼明文
    audits = client.get("/api/audit-logs", headers=caregiver_headers).json()
    denied_logins = [a for a in audits if a["action"] == "login" and a["status"] == "denied"]
    assert len(denied_logins) >= 1
    assert all(secret_pw not in a["detail"] for a in denied_logins)

    # 檢查敏感字元遮罩函式
    masked = redact_sensitive_text(
        'Authorization: Bearer abc.def.ghi password="MyPassword123" x-device-token=tok999'
    )
    assert "abc.def.ghi" not in masked
    assert "MyPassword123" not in masked
    assert "tok999" not in masked
    assert "[REDACTED]" in masked
