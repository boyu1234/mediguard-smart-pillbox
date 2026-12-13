"""FastAPI application for MediGuard Smart Pillbox Management System.

Supports both REST APIs (for unit/integration tests & fallback) and full-duplex
WebSockets (/ws/dashboard and /ws/device/{device_code}) for true sub-100ms
real-time synchronization between ESP32-S3 hardware and caregiver Web App.
"""
from __future__ import annotations

import asyncio
import json
import logging
import sqlite3
import time
import uuid
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.auth import (
    AuthUser,
    create_access_token,
    decode_access_token,
    verify_device_token,
    verify_password,
)
from backend.config import PROJECT_ROOT, Settings, get_settings
from backend.database import get_db_connection, init_db, utc_now_iso, write_audit_log
from backend.logging_config import setup_logging
from backend.schemas import (
    AdherenceEventIngestRequest,
    DeviceThresholdsUpdateRequest,
    LoginRequest,
    RemoteUnlockRequest,
    ScheduleCreateRequest,
    ScheduleToggleRequest,
    TelemetryIngestRequest,
)
from backend.seed import seed_database
from backend.services.pillbox_logic import (
    calculate_adherence_rate,
    evaluate_environment_alert,
    evaluate_lid_open,
    validate_schedule_input,
)

FRONTEND_DIR = PROJECT_ROOT / "frontend"


class RealtimeHub:
    """Manages active WebSocket connections for browsers and ESP32-S3 devices."""

    def __init__(self) -> None:
        self.dashboard_clients: dict[WebSocket, AuthUser] = {}
        self.device_clients: dict[str, WebSocket] = {}
        self.live_telemetry: dict[str, dict[str, Any]] = {}
        self.last_db_write_ts: dict[str, float] = {}
        self.last_saved_state: dict[str, tuple[bool, str, bool]] = {}
        self.seq: int = 0
        self.loop: asyncio.AbstractEventLoop | None = None

    def next_seq(self) -> int:
        self.seq += 1
        return self.seq

    def capture_loop(self) -> None:
        try:
            self.loop = asyncio.get_running_loop()
        except RuntimeError:
            pass

    def schedule_coro(self, coro) -> None:
        if self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(coro, self.loop)
        else:
            coro.close()

    async def send_to_device(self, device_code: str, payload: dict[str, Any]) -> bool:
        ws = self.device_clients.get(device_code)
        if not ws:
            return False
        try:
            await ws.send_text(json.dumps(payload, ensure_ascii=False))
            return True
        except Exception:
            self.device_clients.pop(device_code, None)
            return False

    async def broadcast_raw(self, payload: dict[str, Any]) -> None:
        if not self.dashboard_clients:
            return
        text = json.dumps(payload, ensure_ascii=False)
        dead: list[WebSocket] = []
        for ws in list(self.dashboard_clients.keys()):
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.dashboard_clients.pop(ws, None)

    async def broadcast_dashboard_snapshots(self, build_snapshot_fn, device_code: str = "MEDIBOX-001") -> None:
        if not self.dashboard_clients:
            return
        seq = self.next_seq()
        dead: list[WebSocket] = []
        for ws, user in list(self.dashboard_clients.items()):
            try:
                snapshot = build_snapshot_fn(user, device_code)
                await ws.send_text(
                    json.dumps({"type": "dashboard_update", "seq": seq, "data": snapshot}, ensure_ascii=False)
                )
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.dashboard_clients.pop(ws, None)


def create_app(custom_settings: Settings | None = None, auto_seed: bool = False) -> FastAPI:
    settings = custom_settings or get_settings()
    init_db(settings.db_path)
    if auto_seed:
        seed_database(settings.db_path)

    logger = setup_logging(settings.log_file)
    hub = RealtimeHub()

    app = FastAPI(
        title="MediGuard 智慧藥盒與服藥照護管理系統",
        version="2.0.0",
        description="ESP32-S3 IoT Smart Pillbox + Real-Time WebSocket Caregiver Web App",
    )
    app.state.settings = settings
    app.state.logger = logger
    app.state.hub = hub

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        hub.capture_loop()
        req_id = uuid.uuid4().hex[:8]
        try:
            response = await call_next(request)
            if response.status_code >= 400:
                logger.warning(
                    "HTTP %s %s -> %s",
                    request.method,
                    request.url.path,
                    response.status_code,
                    extra={"request_id": req_id, "status": response.status_code},
                )
            return response
        except Exception as exc:
            logger.exception(
                "Unhandled exception on %s %s: %s",
                request.method,
                request.url.path,
                exc,
                extra={"request_id": req_id, "error_code": "INTERNAL_ERROR"},
            )
            return JSONResponse(
                status_code=500,
                content={"detail": "系統內部錯誤，已寫入系統紀錄，請稍後再試", "request_id": req_id},
            )

    def get_current_user(
        authorization: str | None = Header(default=None),
    ) -> AuthUser:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="缺少或無效的授權憑證（請先登入）",
            )
        token = authorization.removeprefix("Bearer ").strip()
        payload = decode_access_token(token, settings.secret_key)
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="登入憑證已過期或驗證失敗",
            )
        return AuthUser(
            id=int(payload["sub"]),
            username=str(payload["username"]),
            display_name=str(payload["display_name"]),
            role=str(payload["role"]),
        )

    def require_caregiver(
        request: Request,
        user: AuthUser = Depends(get_current_user),
    ) -> AuthUser:
        if user.role != "caregiver":
            with get_db_connection(settings.db_path) as conn:
                write_audit_log(
                    conn,
                    actor_type="user",
                    actor_id=user.username,
                    action=f"{request.method} {request.url.path}",
                    target="rbac_guard",
                    status="denied",
                    detail=f"role={user.role} 嘗試執行照護者專屬操作已遭後端攔截",
                )
            logger.warning(
                "RBAC denied for user=%s role=%s on %s %s",
                user.username,
                user.role,
                request.method,
                request.url.path,
                extra={"actor": user.username, "action": "rbac_check", "status": "denied"},
            )
            notify_browsers("MEDIBOX-001")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="權限不足：僅主要照護者（caregiver）可執行此操作",
            )
        return user

    def authenticate_device(
        device_code: str,
        x_device_token: str | None,
        conn: sqlite3.Connection,
    ) -> sqlite3.Row:
        if not x_device_token:
            write_audit_log(
                conn, "device", device_code, "device_auth", device_code, "denied", "缺少 X-Device-Token"
            )
            conn.commit()
            raise HTTPException(status_code=401, detail="缺少裝置驗證金鑰 (X-Device-Token)")
        device = conn.execute(
            "SELECT * FROM devices WHERE device_code = ?", (device_code,)
        ).fetchone()
        if not device or not verify_device_token(x_device_token, device["api_token_hash"]):
            write_audit_log(
                conn,
                "device",
                device_code,
                "device_auth",
                device_code,
                "denied",
                "裝置代碼不存在或 Token 驗證失敗",
            )
            conn.commit()
            logger.warning(
                "Device authentication failed for device_code=%s",
                device_code,
                extra={"actor": device_code, "action": "device_auth", "status": "denied"},
            )
            raise HTTPException(status_code=401, detail="裝置驗證失敗")
        return device

    def build_dashboard_bundle(user: AuthUser, device_code: str = "MEDIBOX-001") -> dict[str, Any]:
        with get_db_connection(settings.db_path) as conn:
            device = conn.execute(
                """
                SELECT id, device_code, name, temp_max, humidity_max,
                       light_open_threshold, is_locked, pending_command, last_seen_at
                FROM devices WHERE device_code = ?
                """,
                (device_code,),
            ).fetchone()
            if not device:
                raise HTTPException(status_code=404, detail="找不到指定的智慧藥盒裝置")

            latest_env = conn.execute(
                """
                SELECT temperature, humidity, light_raw, lid_is_open, alert_level, recorded_at
                FROM environment_readings
                WHERE device_id = ?
                ORDER BY id DESC LIMIT 1
                """,
                (device["id"],),
            ).fetchone()

            schedules = conn.execute(
                """
                SELECT id, med_name, dosage, scheduled_time, window_minutes, is_active, created_at
                FROM medication_schedules
                WHERE device_id = ?
                ORDER BY scheduled_time ASC, id ASC
                """,
                (device["id"],),
            ).fetchall()

            adherence_rows = conn.execute(
                """
                SELECT a.id, a.event_uuid, a.schedule_id, a.event_type,
                       a.lid_opened_confirmed, a.button_confirmed,
                       a.recorded_at, a.synced_at, a.note, s.med_name
                FROM adherence_logs a
                LEFT JOIN medication_schedules s ON a.schedule_id = s.id
                WHERE a.device_id = ?
                ORDER BY a.id DESC LIMIT 20
                """,
                (device["id"],),
            ).fetchall()

            env_history = conn.execute(
                """
                SELECT id, temperature, humidity, light_raw, lid_is_open, alert_level, recorded_at
                FROM environment_readings
                WHERE device_id = ?
                ORDER BY id DESC LIMIT 30
                """,
                (device["id"],),
            ).fetchall()

            audit_rows = conn.execute(
                """
                SELECT id, actor_type, actor_id, action, target, status, detail, created_at
                FROM audit_logs
                ORDER BY id DESC LIMIT 40
                """,
            ).fetchall()

            taken_count = sum(
                1
                for r in adherence_rows
                if r["event_type"] in ("scheduled_taken", "offline_synced")
            )
            missed_count = sum(1 for r in adherence_rows if r["event_type"] == "missed")
            total_eval = taken_count + missed_count
            adherence_rate = calculate_adherence_rate(total_eval, taken_count) if total_eval > 0 else 100.0

            device_dict = dict(device)
            device_dict["ws_online"] = device_code in hub.device_clients
            live_env = hub.live_telemetry.get(device_code)
            latest_env_dict = live_env if live_env else (dict(latest_env) if latest_env else None)

            return {
                "user": {
                    "username": user.username,
                    "display_name": user.display_name,
                    "role": user.role,
                },
                "device": device_dict,
                "latest_environment": latest_env_dict,
                "schedules": [dict(r) for r in schedules],
                "adherence_logs": [dict(r) for r in adherence_rows],
                "environment_history": [dict(r) for r in env_history],
                "audit_logs": [dict(r) for r in audit_rows],
                "summary": {
                    "active_schedules": sum(1 for s in schedules if s["is_active"]),
                    "taken_count": taken_count,
                    "missed_count": missed_count,
                    "adherence_rate": adherence_rate,
                },
            }

    def build_device_config_payload(conn: sqlite3.Connection, device: sqlite3.Row, consume_cmd: bool = True) -> dict[str, Any]:
        command = device["pending_command"] if consume_cmd else None
        now = utc_now_iso()
        if consume_cmd:
            conn.execute(
                "UPDATE devices SET pending_command = NULL, last_seen_at = ? WHERE id = ?",
                (now, device["id"]),
            )
            if command:
                write_audit_log(
                    conn,
                    "device",
                    device["device_code"],
                    "consume_command",
                    device["device_code"],
                    "success",
                    f"裝置已領取並清除一次性指令：{command}",
                )
        schedules = conn.execute(
            """
            SELECT id, med_name, dosage, scheduled_time, window_minutes
            FROM medication_schedules
            WHERE device_id = ? AND is_active = 1
            ORDER BY scheduled_time ASC
            """,
            (device["id"],),
        ).fetchall()
        return {
            "type": "config",
            "device_code": device["device_code"],
            "server_time_utc": now,
            "thresholds": {
                "temp_max": device["temp_max"],
                "humidity_max": device["humidity_max"],
                "light_open_threshold": device["light_open_threshold"],
            },
            "command": command,
            "schedules": [dict(s) for s in schedules],
        }

    def notify_browsers(device_code: str = "MEDIBOX-001") -> None:
        hub.schedule_coro(hub.broadcast_dashboard_snapshots(build_dashboard_bundle, device_code))

    def push_config_to_connected_device(device_code: str) -> None:
        if device_code not in hub.device_clients:
            return
        with get_db_connection(settings.db_path) as conn:
            device = conn.execute(
                "SELECT * FROM devices WHERE device_code = ?", (device_code,)
            ).fetchone()
            if not device:
                return
            payload = build_device_config_payload(conn, device, consume_cmd=True)
        hub.schedule_coro(hub.send_to_device(device_code, payload))

    def process_telemetry_core(
        conn: sqlite3.Connection,
        device: sqlite3.Row,
        temperature: float,
        humidity: float,
        light_raw: int,
        is_locked: bool,
        recorded_at: str | None = None,
        force_db_write: bool = True,
    ) -> dict[str, Any]:
        assessment = evaluate_environment_alert(
            temperature,
            humidity,
            temp_max=float(device["temp_max"]),
            humidity_max=float(device["humidity_max"]),
        )
        lid_open = evaluate_lid_open(light_raw, int(device["light_open_threshold"]))
        ts = recorded_at or utc_now_iso()
        device_code = device["device_code"]

        # Always update ultra-fast in-memory live snapshot
        hub.live_telemetry[device_code] = {
            "temperature": temperature,
            "humidity": humidity,
            "light_raw": light_raw,
            "lid_is_open": 1 if lid_open else 0,
            "alert_level": assessment.alert_level,
            "recorded_at": ts,
        }

        now_mono = time.monotonic()
        state_tuple = (lid_open, assessment.alert_level, is_locked)
        should_write_db = (
            force_db_write
            or hub.last_saved_state.get(device_code) != state_tuple
            or (now_mono - hub.last_db_write_ts.get(device_code, 0.0)) >= 3.0
        )

        if should_write_db:
            conn.execute(
                """
                INSERT INTO environment_readings (
                    device_id, temperature, humidity, light_raw, lid_is_open, alert_level, recorded_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    device["id"],
                    temperature,
                    humidity,
                    light_raw,
                    1 if lid_open else 0,
                    assessment.alert_level,
                    ts,
                ),
            )
            hub.last_db_write_ts[device_code] = now_mono
            prev_alert = hub.last_saved_state.get(device_code, (False, "normal", True))[1]
            hub.last_saved_state[device_code] = state_tuple

            if assessment.alert_level in ("warning", "critical") and (
                force_db_write or prev_alert != assessment.alert_level
            ):
                write_audit_log(
                    conn,
                    "device",
                    device_code,
                    "env_alert",
                    device_code,
                    "error" if assessment.alert_level == "critical" else "success",
                    f"{assessment.alert_level}: {', '.join(assessment.reasons)}",
                )

        conn.execute(
            "UPDATE devices SET is_locked = ?, last_seen_at = ? WHERE id = ?",
            (1 if is_locked else 0, utc_now_iso(), device["id"]),
        )
        return {
            "accepted": True,
            "alert_level": assessment.alert_level,
            "reasons": list(assessment.reasons),
            "lid_is_open": lid_open,
        }

    # ---------------- Health & Auth ----------------

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "service": "mediguard-api", "server_time_utc": utc_now_iso()}

    @app.post("/api/auth/login")
    def login(body: LoginRequest) -> dict[str, Any]:
        with get_db_connection(settings.db_path) as conn:
            row = conn.execute(
                "SELECT id, username, password_hash, display_name, role FROM users WHERE username = ?",
                (body.username.strip(),),
            ).fetchone()
            if not row or not verify_password(body.password, row["password_hash"]):
                write_audit_log(
                    conn,
                    actor_type="user",
                    actor_id=body.username.strip() or "anonymous",
                    action="login",
                    target="auth",
                    status="denied",
                    detail="帳號或密碼錯誤",
                )
                conn.commit()
                logger.warning(
                    "Failed login attempt for username=%s",
                    body.username.strip(),
                    extra={"actor": body.username.strip(), "action": "login", "status": "denied"},
                )
                raise HTTPException(status_code=401, detail="帳號或密碼錯誤")

            user = AuthUser(
                id=row["id"],
                username=row["username"],
                display_name=row["display_name"],
                role=row["role"],
            )
            token = create_access_token(user, settings.secret_key, settings.token_ttl_seconds)
            write_audit_log(
                conn,
                actor_type="user",
                actor_id=user.username,
                action="login",
                target="auth",
                status="success",
                detail=f"role={user.role} 登入成功",
            )
            logger.info(
                "User login success username=%s role=%s",
                user.username,
                user.role,
                extra={"actor": user.username, "action": "login", "status": "success"},
            )
            return {
                "access_token": token,
                "token_type": "bearer",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "display_name": user.display_name,
                    "role": user.role,
                },
            }

    @app.get("/api/auth/me")
    def auth_me(user: AuthUser = Depends(get_current_user)) -> dict[str, Any]:
        return {
            "id": user.id,
            "username": user.username,
            "display_name": user.display_name,
            "role": user.role,
        }

    # ---------------- Dashboard & Schedules (User APIs) ----------------

    @app.get("/api/dashboard")
    def get_dashboard(
        device_code: str = "MEDIBOX-001",
        user: AuthUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        bundle = build_dashboard_bundle(user, device_code)
        return {
            "user": bundle["user"],
            "device": bundle["device"],
            "latest_environment": bundle["latest_environment"],
            "schedules": bundle["schedules"],
            "adherence_logs": bundle["adherence_logs"],
            "summary": bundle["summary"],
        }

    @app.get("/api/schedules")
    def list_schedules(
        device_code: str = "MEDIBOX-001",
        user: AuthUser = Depends(get_current_user),
    ) -> list[dict[str, Any]]:
        with get_db_connection(settings.db_path) as conn:
            device = conn.execute(
                "SELECT id FROM devices WHERE device_code = ?", (device_code,)
            ).fetchone()
            if not device:
                raise HTTPException(status_code=404, detail="找不到裝置")
            rows = conn.execute(
                """
                SELECT id, med_name, dosage, scheduled_time, window_minutes, is_active, created_at
                FROM medication_schedules
                WHERE device_id = ?
                ORDER BY scheduled_time ASC
                """,
                (device["id"],),
            ).fetchall()
            return [dict(r) for r in rows]

    @app.post("/api/schedules", status_code=201)
    def create_schedule(
        body: ScheduleCreateRequest,
        user: AuthUser = Depends(require_caregiver),
    ) -> dict[str, Any]:
        with get_db_connection(settings.db_path) as conn:
            device = conn.execute(
                "SELECT id FROM devices WHERE device_code = ?", (body.device_code,)
            ).fetchone()
            if not device:
                raise HTTPException(status_code=404, detail="找不到指定藥盒裝置")

            existing = conn.execute(
                "SELECT scheduled_time, med_name FROM medication_schedules WHERE device_id = ?",
                (device["id"],),
            ).fetchall()
            existing_pairs = [(r["scheduled_time"], r["med_name"]) for r in existing]

            try:
                clean_name, clean_dosage, clean_time, clean_window = validate_schedule_input(
                    body.med_name,
                    body.dosage,
                    body.scheduled_time,
                    body.window_minutes,
                    existing_pairs=existing_pairs,
                )
            except ValueError as err:
                msg = str(err)
                code = 409 if "重複排程" in msg else 422
                write_audit_log(
                    conn, "user", user.username, "create_schedule", body.device_code, "error", msg
                )
                conn.commit()
                raise HTTPException(status_code=code, detail=msg)

            now = utc_now_iso()
            cur = conn.execute(
                """
                INSERT INTO medication_schedules (
                    device_id, med_name, dosage, scheduled_time, window_minutes,
                    is_active, created_by, created_at
                )
                VALUES (?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (device["id"], clean_name, clean_dosage, clean_time, clean_window, user.id, now),
            )
            sched_id = cur.lastrowid
            write_audit_log(
                conn,
                "user",
                user.username,
                "create_schedule",
                f"schedule:{sched_id}",
                "success",
                f"{clean_time} {clean_name} ({clean_dosage})",
            )

        push_config_to_connected_device(body.device_code)
        notify_browsers(body.device_code)
        return {
            "id": sched_id,
            "med_name": clean_name,
            "dosage": clean_dosage,
            "scheduled_time": clean_time,
            "window_minutes": clean_window,
            "is_active": 1,
            "created_at": now,
        }

    @app.patch("/api/schedules/{schedule_id}")
    def toggle_schedule(
        schedule_id: int,
        body: ScheduleToggleRequest,
        user: AuthUser = Depends(require_caregiver),
    ) -> dict[str, Any]:
        with get_db_connection(settings.db_path) as conn:
            row = conn.execute(
                """
                SELECT s.id, s.med_name, d.device_code
                FROM medication_schedules s JOIN devices d ON s.device_id = d.id
                WHERE s.id = ?
                """,
                (schedule_id,),
            ).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="找不到指定排程")
            new_val = 1 if body.is_active else 0
            conn.execute(
                "UPDATE medication_schedules SET is_active = ? WHERE id = ?",
                (new_val, schedule_id),
            )
            write_audit_log(
                conn,
                "user",
                user.username,
                "toggle_schedule",
                f"schedule:{schedule_id}",
                "success",
                f"is_active={new_val}",
            )
            device_code = row["device_code"]

        push_config_to_connected_device(device_code)
        notify_browsers(device_code)
        return {"id": schedule_id, "is_active": new_val}

    @app.delete("/api/schedules/{schedule_id}")
    def delete_schedule(
        schedule_id: int,
        user: AuthUser = Depends(require_caregiver),
    ) -> dict[str, Any]:
        with get_db_connection(settings.db_path) as conn:
            row = conn.execute(
                """
                SELECT s.id, s.med_name, d.device_code
                FROM medication_schedules s JOIN devices d ON s.device_id = d.id
                WHERE s.id = ?
                """,
                (schedule_id,),
            ).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="找不到指定排程")
            device_code = row["device_code"]
            conn.execute("DELETE FROM medication_schedules WHERE id = ?", (schedule_id,))
            write_audit_log(
                conn,
                "user",
                user.username,
                "delete_schedule",
                f"schedule:{schedule_id}",
                "success",
                f"已刪除排程 {row['med_name']}",
            )

        push_config_to_connected_device(device_code)
        notify_browsers(device_code)
        return {"deleted": True, "id": schedule_id}

    @app.put("/api/devices/{device_code}/thresholds")
    def update_device_thresholds(
        device_code: str,
        body: DeviceThresholdsUpdateRequest,
        user: AuthUser = Depends(require_caregiver),
    ) -> dict[str, Any]:
        with get_db_connection(settings.db_path) as conn:
            dev = conn.execute(
                "SELECT id FROM devices WHERE device_code = ?", (device_code,)
            ).fetchone()
            if not dev:
                raise HTTPException(status_code=404, detail="找不到指定藥盒裝置")
            conn.execute(
                """
                UPDATE devices
                SET temp_max = ?, humidity_max = ?, light_open_threshold = ?
                WHERE id = ?
                """,
                (body.temp_max, body.humidity_max, body.light_open_threshold, dev["id"]),
            )
            write_audit_log(
                conn,
                "user",
                user.username,
                "update_thresholds",
                device_code,
                "success",
                f"temp_max={body.temp_max}, humidity_max={body.humidity_max}, light={body.light_open_threshold}",
            )

        # Immediately re-evaluate live telemetry against the new thresholds
        live = hub.live_telemetry.get(device_code)
        if live:
            try:
                assessment = evaluate_environment_alert(
                    live["temperature"], live["humidity"], body.temp_max, body.humidity_max
                )
                live["alert_level"] = assessment.alert_level
                live["lid_is_open"] = 1 if evaluate_lid_open(live["light_raw"], body.light_open_threshold) else 0
            except ValueError:
                pass

        push_config_to_connected_device(device_code)
        notify_browsers(device_code)
        return {
            "device_code": device_code,
            "temp_max": body.temp_max,
            "humidity_max": body.humidity_max,
            "light_open_threshold": body.light_open_threshold,
        }

    @app.post("/api/devices/{device_code}/remote-unlock")
    async def trigger_remote_unlock(
        device_code: str,
        body: RemoteUnlockRequest,
        user: AuthUser = Depends(require_caregiver),
    ) -> dict[str, Any]:
        pushed_live = False
        with get_db_connection(settings.db_path) as conn:
            dev = conn.execute(
                "SELECT id FROM devices WHERE device_code = ?", (device_code,)
            ).fetchone()
            if not dev:
                raise HTTPException(status_code=404, detail="找不到指定藥盒裝置")
            if device_code in hub.device_clients:
                pushed_live = await hub.send_to_device(
                    device_code, {"type": "cmd", "command": "UNLOCK"}
                )
            if not pushed_live:
                conn.execute(
                    "UPDATE devices SET pending_command = 'UNLOCK' WHERE id = ?", (dev["id"],)
                )
            else:
                conn.execute(
                    "UPDATE devices SET pending_command = NULL, is_locked = 0, last_seen_at = ? WHERE id = ?",
                    (utc_now_iso(), dev["id"]),
                )
            write_audit_log(
                conn,
                "user",
                user.username,
                "remote_unlock",
                device_code,
                "success",
                f"已{'即時推播' if pushed_live else '排入'}遠端解鎖指令：{body.reason}",
            )

        await hub.broadcast_dashboard_snapshots(build_dashboard_bundle, device_code)
        return {"queued": True, "pushed_live": pushed_live, "device_code": device_code, "command": "UNLOCK"}

    @app.post("/api/devices/{device_code}/remote-lock")
    async def trigger_remote_lock(
        device_code: str,
        body: RemoteUnlockRequest,
        user: AuthUser = Depends(require_caregiver),
    ) -> dict[str, Any]:
        pushed_live = False
        with get_db_connection(settings.db_path) as conn:
            dev = conn.execute(
                "SELECT id FROM devices WHERE device_code = ?", (device_code,)
            ).fetchone()
            if not dev:
                raise HTTPException(status_code=404, detail="找不到指定藥盒裝置")
            if device_code in hub.device_clients:
                pushed_live = await hub.send_to_device(
                    device_code, {"type": "cmd", "command": "LOCK"}
                )
            if not pushed_live:
                conn.execute(
                    "UPDATE devices SET pending_command = 'LOCK' WHERE id = ?", (dev["id"],)
                )
            else:
                conn.execute(
                    "UPDATE devices SET pending_command = NULL, is_locked = 1, last_seen_at = ? WHERE id = ?",
                    (utc_now_iso(), dev["id"]),
                )
            write_audit_log(
                conn,
                "user",
                user.username,
                "remote_lock",
                device_code,
                "success",
                f"已{'即時推播' if pushed_live else '排入'}遠端上鎖指令：{body.reason}",
            )

        await hub.broadcast_dashboard_snapshots(build_dashboard_bundle, device_code)
        return {"queued": True, "pushed_live": pushed_live, "device_code": device_code, "command": "LOCK"}

    @app.get("/api/environment/history")
    def get_environment_history(
        device_code: str = "MEDIBOX-001",
        limit: int = 30,
        user: AuthUser = Depends(get_current_user),
    ) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 100))
        with get_db_connection(settings.db_path) as conn:
            dev = conn.execute(
                "SELECT id FROM devices WHERE device_code = ?", (device_code,)
            ).fetchone()
            if not dev:
                raise HTTPException(status_code=404, detail="找不到裝置")
            rows = conn.execute(
                """
                SELECT id, temperature, humidity, light_raw, lid_is_open, alert_level, recorded_at
                FROM environment_readings
                WHERE device_id = ?
                ORDER BY id DESC LIMIT ?
                """,
                (dev["id"], safe_limit),
            ).fetchall()
            return [dict(r) for r in rows]

    @app.get("/api/audit-logs")
    def get_audit_logs(
        limit: int = 40,
        user: AuthUser = Depends(get_current_user),
    ) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 100))
        with get_db_connection(settings.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, actor_type, actor_id, action, target, status, detail, created_at
                FROM audit_logs
                ORDER BY id DESC LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    # ---------------- ESP32-S3 Device REST Endpoints ----------------

    @app.post("/api/device/telemetry", status_code=201)
    def ingest_telemetry(
        body: TelemetryIngestRequest,
        x_device_token: str | None = Header(default=None),
    ) -> dict[str, Any]:
        with get_db_connection(settings.db_path) as conn:
            device = authenticate_device(body.device_code, x_device_token, conn)
            try:
                res = process_telemetry_core(
                    conn,
                    device,
                    body.temperature,
                    body.humidity,
                    body.light_raw,
                    body.is_locked,
                    body.recorded_at,
                    force_db_write=True,
                )
            except ValueError as err:
                msg = str(err)
                write_audit_log(
                    conn, "device", body.device_code, "telemetry_ingest", body.device_code, "error", msg
                )
                conn.commit()
                logger.error(
                    "Invalid telemetry packet from device=%s: %s",
                    body.device_code,
                    msg,
                    extra={"actor": body.device_code, "action": "telemetry_ingest", "error_code": "INVALID_SENSOR_DATA"},
                )
                raise HTTPException(status_code=422, detail=msg)

        notify_browsers(body.device_code)
        return res

    @app.post("/api/device/events")
    def ingest_adherence_event(
        body: AdherenceEventIngestRequest,
        x_device_token: str | None = Header(default=None),
    ) -> dict[str, Any]:
        with get_db_connection(settings.db_path) as conn:
            device = authenticate_device(body.device_code, x_device_token, conn)

            existing = conn.execute(
                "SELECT id, event_uuid FROM adherence_logs WHERE event_uuid = ?",
                (body.event_uuid,),
            ).fetchone()
            if existing:
                logger.info(
                    "Duplicate event ignored idempotently event_uuid=%s device=%s",
                    body.event_uuid,
                    body.device_code,
                    extra={"actor": body.device_code, "action": "event_ingest", "status": "duplicate"},
                )
                return {
                    "accepted": True,
                    "duplicate": True,
                    "id": existing["id"],
                    "event_uuid": existing["event_uuid"],
                }

            now = utc_now_iso()
            recorded_at = body.recorded_at or now
            cur = conn.execute(
                """
                INSERT INTO adherence_logs (
                    event_uuid, device_id, schedule_id, event_type,
                    lid_opened_confirmed, button_confirmed, recorded_at, synced_at, note
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    body.event_uuid,
                    device["id"],
                    body.schedule_id,
                    body.event_type,
                    1 if body.lid_opened_confirmed else 0,
                    1 if body.button_confirmed else 0,
                    recorded_at,
                    now,
                    body.note,
                ),
            )
            conn.execute(
                "UPDATE devices SET last_seen_at = ? WHERE id = ?", (now, device["id"])
            )
            write_audit_log(
                conn,
                "device",
                body.device_code,
                "adherence_event",
                f"event:{body.event_uuid}",
                "success",
                f"type={body.event_type}, lid={body.lid_opened_confirmed}, btn={body.button_confirmed}",
            )
            row_id = cur.lastrowid

        notify_browsers(body.device_code)
        return {
            "accepted": True,
            "duplicate": False,
            "id": row_id,
            "event_uuid": body.event_uuid,
        }

    @app.get("/api/device/sync/{device_code}")
    def sync_device_config(
        device_code: str,
        x_device_token: str | None = Header(default=None),
    ) -> dict[str, Any]:
        with get_db_connection(settings.db_path) as conn:
            device = authenticate_device(device_code, x_device_token, conn)
            payload = build_device_config_payload(conn, device, consume_cmd=True)
            payload.pop("type", None)
            return payload

    # ---------------- Real-Time WebSocket Endpoints ----------------

    @app.websocket("/ws/dashboard")
    async def ws_dashboard(websocket: WebSocket, token: str = "", device_code: str = "MEDIBOX-001"):
        hub.capture_loop()
        payload = decode_access_token(token, settings.secret_key)
        if not payload:
            await websocket.close(code=1008, reason="Unauthorized")
            return

        user = AuthUser(
            id=int(payload["sub"]),
            username=str(payload["username"]),
            display_name=str(payload["display_name"]),
            role=str(payload["role"]),
        )
        await websocket.accept()
        hub.dashboard_clients[websocket] = user

        try:
            # Push initial snapshot immediately upon connect
            snapshot = build_dashboard_bundle(user, device_code)
            await websocket.send_text(
                json.dumps({"type": "dashboard_update", "seq": hub.next_seq(), "data": snapshot}, ensure_ascii=False)
            )
            while True:
                # Keepalive receive loop (browser may send ping)
                msg = await websocket.receive_text()
                if msg == "ping":
                    await websocket.send_text('{"type":"pong"}')
        except WebSocketDisconnect:
            pass
        finally:
            hub.dashboard_clients.pop(websocket, None)

    @app.websocket("/ws/device/{device_code}")
    async def ws_device(websocket: WebSocket, device_code: str, token: str = ""):
        hub.capture_loop()
        raw_token = token or websocket.headers.get("x-device-token", "")
        with get_db_connection(settings.db_path) as conn:
            device = conn.execute(
                "SELECT * FROM devices WHERE device_code = ?", (device_code,)
            ).fetchone()
            if not device or not verify_device_token(raw_token, device["api_token_hash"]):
                write_audit_log(
                    conn, "device", device_code, "device_ws_auth", device_code, "denied", "WebSocket 裝置驗證失敗"
                )
                conn.commit()
                await websocket.close(code=1008, reason="Unauthorized device")
                return
            initial_cfg = build_device_config_payload(conn, device, consume_cmd=True)

        await websocket.accept()
        hub.device_clients[device_code] = websocket
        logger.info(
            "ESP32-S3 WebSocket connected device=%s",
            device_code,
            extra={"actor": device_code, "action": "device_ws_connect", "status": "success"},
        )
        await websocket.send_text(json.dumps(initial_cfg, ensure_ascii=False))
        await hub.broadcast_dashboard_snapshots(build_dashboard_bundle, device_code)

        try:
            while True:
                raw_msg = await websocket.receive_text()
                try:
                    data = json.loads(raw_msg)
                except json.JSONDecodeError:
                    continue

                msg_type = data.get("type")
                if msg_type == "telemetry":
                    tick_payload = None
                    with get_db_connection(settings.db_path) as conn:
                        dev = conn.execute(
                            "SELECT * FROM devices WHERE device_code = ?", (device_code,)
                        ).fetchone()
                        if not dev:
                            continue
                        try:
                            res = process_telemetry_core(
                                conn,
                                dev,
                                float(data["temperature"]),
                                float(data["humidity"]),
                                int(data["light_raw"]),
                                bool(data.get("is_locked", True)),
                                data.get("recorded_at"),
                                force_db_write=False,
                            )
                            now_ts = utc_now_iso()
                            tick_payload = {
                                "type": "telemetry_tick",
                                "seq": hub.next_seq(),
                                "device_code": device_code,
                                "ws_online": True,
                                "is_locked": 1 if bool(data.get("is_locked", True)) else 0,
                                "last_seen_at": now_ts,
                                "temp_max": float(dev["temp_max"]),
                                "humidity_max": float(dev["humidity_max"]),
                                "light_open_threshold": int(dev["light_open_threshold"]),
                                "environment": {
                                    "temperature": float(data["temperature"]),
                                    "humidity": float(data["humidity"]),
                                    "light_raw": int(data["light_raw"]),
                                    "lid_is_open": 1 if res["lid_is_open"] else 0,
                                    "alert_level": res["alert_level"],
                                    "recorded_at": now_ts,
                                },
                            }
                        except (ValueError, KeyError, TypeError) as err:
                            write_audit_log(
                                conn, "device", device_code, "telemetry_ingest", device_code, "error", str(err)
                            )
                            conn.commit()
                            continue
                    if tick_payload:
                        await hub.broadcast_raw(tick_payload)

                elif msg_type == "event":
                    ev_uuid = str(data.get("event_uuid", ""))
                    if len(ev_uuid) < 8:
                        continue
                    with get_db_connection(settings.db_path) as conn:
                        dev = conn.execute(
                            "SELECT * FROM devices WHERE device_code = ?", (device_code,)
                        ).fetchone()
                        if not dev:
                            continue
                        existing = conn.execute(
                            "SELECT id FROM adherence_logs WHERE event_uuid = ?", (ev_uuid,)
                        ).fetchone()
                        if not existing:
                            now = utc_now_iso()
                            conn.execute(
                                """
                                INSERT INTO adherence_logs (
                                    event_uuid, device_id, schedule_id, event_type,
                                    lid_opened_confirmed, button_confirmed, recorded_at, synced_at, note
                                )
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    ev_uuid,
                                    dev["id"],
                                    data.get("schedule_id"),
                                    str(data.get("event_type", "manual_unlock")),
                                    1 if data.get("lid_opened_confirmed") else 0,
                                    1 if data.get("button_confirmed") else 0,
                                    data.get("recorded_at") or now,
                                    now,
                                    str(data.get("note", ""))[:200],
                                ),
                            )
                            write_audit_log(
                                conn,
                                "device",
                                device_code,
                                "adherence_event",
                                f"event:{ev_uuid}",
                                "success",
                                f"ws type={data.get('event_type')}",
                            )
                    await websocket.send_text(json.dumps({"type": "event_ack", "event_uuid": ev_uuid}))
                    await hub.broadcast_dashboard_snapshots(build_dashboard_bundle, device_code)

        except WebSocketDisconnect:
            pass
        finally:
            if hub.device_clients.get(device_code) is websocket:
                hub.device_clients.pop(device_code, None)
            await hub.broadcast_dashboard_snapshots(build_dashboard_bundle, device_code)

    # ---------------- Static Frontend ----------------

    if FRONTEND_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

        @app.get("/")
        def serve_index():
            return FileResponse(FRONTEND_DIR / "index.html")

    return app


app = create_app(auto_seed=True)
