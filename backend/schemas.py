"""Pydantic schemas for request validation and API responses."""
from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class ScheduleCreateRequest(BaseModel):
    device_code: str = Field(default="MEDIBOX-001", min_length=1, max_length=40)
    med_name: str = Field(..., max_length=100)
    dosage: str = Field(..., max_length=60)
    scheduled_time: str = Field(..., description="24-hour HH:MM")
    window_minutes: int = Field(default=30)


class ScheduleToggleRequest(BaseModel):
    is_active: bool


class DeviceThresholdsUpdateRequest(BaseModel):
    temp_max: float = Field(..., ge=10.0, le=45.0)
    humidity_max: float = Field(..., ge=30.0, le=85.0)
    light_open_threshold: int = Field(..., ge=100, le=4000)


class RemoteUnlockRequest(BaseModel):
    reason: str = Field(default="caregiver_remote_unlock", min_length=1, max_length=120)


class TelemetryIngestRequest(BaseModel):
    device_code: str = Field(..., min_length=1, max_length=40)
    temperature: float
    humidity: float
    light_raw: int
    is_locked: bool = True
    recorded_at: str | None = None


class AdherenceEventIngestRequest(BaseModel):
    event_uuid: str = Field(..., min_length=8, max_length=64)
    device_code: str = Field(..., min_length=1, max_length=40)
    schedule_id: int | None = None
    event_type: str = Field(
        ...,
        pattern="^(scheduled_taken|missed|manual_unlock|tamper_open|offline_synced)$",
    )
    lid_opened_confirmed: bool = False
    button_confirmed: bool = False
    recorded_at: str | None = None
    note: str = Field(default="", max_length=200)
