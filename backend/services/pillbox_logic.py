"""Core domain logic for MediGuard Smart Pillbox.

All functions in this module are pure and deterministic so they can be
rigorously unit-tested (G2) without hardware or database dependencies.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Iterable

TIME_HHMM_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")

# DHT11 hardware valid specification limits (plus sanity margin)
DHT11_MIN_TEMP_C = 0.0
DHT11_MAX_TEMP_C = 50.0
DHT11_MIN_HUMIDITY = 20.0
DHT11_MAX_HUMIDITY = 90.0

# ESP32-S3 12-bit ADC limits
ADC_MIN = 0
ADC_MAX = 4095

# Drug storage default thresholds (room temp <= 25~30C, RH <= 65%)
DEFAULT_TEMP_MAX_C = 30.0
DEFAULT_HUMIDITY_MAX_PCT = 65.0
CRITICAL_TEMP_DELTA_C = 5.0
CRITICAL_HUMIDITY_DELTA_PCT = 15.0


@dataclass(frozen=True)
class EnvironmentAssessment:
    alert_level: str  # "normal" | "warning" | "critical"
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class DoseWindowResult:
    allowed_to_unlock: bool
    status: str  # "open_window" | "already_taken" | "outside_window"
    minutes_diff: int


def parse_hhmm_to_minutes(hhmm: str) -> int:
    """Parse 'HH:MM' (24-hour) into minutes since midnight (0..1439)."""
    if not isinstance(hhmm, str):
        raise ValueError("scheduled_time 必須為字串格式 HH:MM")
    cleaned = hhmm.strip()
    match = TIME_HHMM_RE.match(cleaned)
    if not match:
        raise ValueError(f"時間格式錯誤：'{hhmm}'，必須為 24 小時制 HH:MM（例如 08:30）")
    hour = int(match.group(1))
    minute = int(match.group(2))
    return hour * 60 + minute


def validate_schedule_input(
    med_name: str,
    dosage: str,
    scheduled_time: str,
    window_minutes: int,
    existing_pairs: Iterable[tuple[str, str]] = (),
) -> tuple[str, str, str, int]:
    """Validate medication schedule creation/update inputs.

    Rejects blank strings, malformed HH:MM times, out-of-range window minutes,
    and duplicate (scheduled_time, normalized med_name) entries.
    """
    if not isinstance(med_name, str) or not med_name.strip():
        raise ValueError("藥品名稱不可為空白")
    clean_name = med_name.strip()
    if len(clean_name) > 80:
        raise ValueError("藥品名稱長度不可超過 80 字元")

    if not isinstance(dosage, str) or not dosage.strip():
        raise ValueError("劑量說明不可為空白（例如：1 顆）")
    clean_dosage = dosage.strip()
    if len(clean_dosage) > 40:
        raise ValueError("劑量說明長度不可超過 40 字元")

    clean_time = scheduled_time.strip() if isinstance(scheduled_time, str) else ""
    parse_hhmm_to_minutes(clean_time)

    if isinstance(window_minutes, bool) or not isinstance(window_minutes, int):
        raise ValueError("允許服藥視窗時間必須為整數（分鐘）")
    if window_minutes < 5 or window_minutes > 180:
        raise ValueError("允許服藥視窗時間必須介於 5 至 180 分鐘之間")

    normalized_key = (clean_time, clean_name.lower())
    for ex_time, ex_name in existing_pairs:
        if (ex_time.strip(), ex_name.strip().lower()) == normalized_key:
            raise ValueError(f"重複排程：{clean_time} 已存在相同藥品 '{clean_name}'")

    return clean_name, clean_dosage, clean_time, window_minutes


def evaluate_environment_alert(
    temperature: float,
    humidity: float,
    temp_max: float = DEFAULT_TEMP_MAX_C,
    humidity_max: float = DEFAULT_HUMIDITY_MAX_PCT,
) -> EnvironmentAssessment:
    """Validate DHT11 sensor readings and evaluate medication storage safety.

    Raises ValueError for NaN/Inf or physically impossible DHT11 readings
    so corrupted sensor packets do not trigger false alarms or pollute DB.
    """
    for label, value in (("temperature", temperature), ("humidity", humidity)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{label} 必須為數值")
        if math.isnan(value) or math.isinf(value):
            raise ValueError(f"{label} 不可為 NaN 或無限大")

    if not (DHT11_MIN_TEMP_C <= temperature <= DHT11_MAX_TEMP_C):
        raise ValueError(
            f"溫度讀數 {temperature}°C 超出 DHT11 合理範圍 ({DHT11_MIN_TEMP_C}~{DHT11_MAX_TEMP_C}°C)"
        )
    if not (DHT11_MIN_HUMIDITY <= humidity <= DHT11_MAX_HUMIDITY):
        raise ValueError(
            f"濕度讀數 {humidity}% 超出 DHT11 合理範圍 ({DHT11_MIN_HUMIDITY}~{DHT11_MAX_HUMIDITY}%)"
        )

    if temp_max <= 0 or temp_max > 50 or humidity_max <= 0 or humidity_max > 100:
        raise ValueError("警示門檻設定超出合理範圍")

    reasons: list[str] = []
    level = "normal"

    if temperature >= temp_max + CRITICAL_TEMP_DELTA_C:
        level = "critical"
        reasons.append(f"嚴重過熱 ({temperature:.1f}°C >= {temp_max + CRITICAL_TEMP_DELTA_C:.1f}°C)")
    elif temperature > temp_max:
        level = "warning"
        reasons.append(f"溫度偏高 ({temperature:.1f}°C > {temp_max:.1f}°C)")

    if humidity >= humidity_max + CRITICAL_HUMIDITY_DELTA_PCT:
        level = "critical"
        reasons.append(
            f"嚴重潮濕 ({humidity:.1f}% >= {humidity_max + CRITICAL_HUMIDITY_DELTA_PCT:.1f}%)"
        )
    elif humidity > humidity_max:
        if level != "critical":
            level = "warning"
        reasons.append(f"濕度偏高 ({humidity:.1f}% > {humidity_max:.1f}%)")

    return EnvironmentAssessment(alert_level=level, reasons=tuple(reasons))


def evaluate_lid_open(light_raw: int, open_threshold: int) -> bool:
    """Determine if pillbox lid is opened based on KY-018 photoresistor ADC reading.

    KY-018 analog output on ESP32-S3 (12-bit ADC: 0..4095).
    Higher raw reading (or configured polarity in firmware) above threshold
    indicates ambient light entered the box (lid open).
    """
    if isinstance(light_raw, bool) or not isinstance(light_raw, int):
        raise ValueError("光敏電阻讀數必須為整數")
    if not (ADC_MIN <= light_raw <= ADC_MAX):
        raise ValueError(f"光敏讀數 {light_raw} 超出 ESP32-S3 12-bit ADC 範圍 ({ADC_MIN}..{ADC_MAX})")
    if isinstance(open_threshold, bool) or not isinstance(open_threshold, int):
        raise ValueError("開盒光照門檻必須為整數")
    if not (ADC_MIN <= open_threshold <= ADC_MAX):
        raise ValueError(f"開盒光照門檻 {open_threshold} 超出合理範圍 ({ADC_MIN}..{ADC_MAX})")

    return light_raw >= open_threshold


def evaluate_dose_window(
    scheduled_time: str,
    current_time: str,
    window_minutes: int,
    already_taken_today: bool = False,
) -> DoseWindowResult:
    """Check whether the pillbox servo lock should unlock for a scheduled dose.

    Enforces anti-double-dosing: even inside the active time window,
    if already_taken_today is True, unlocking is denied.
    """
    sched_min = parse_hhmm_to_minutes(scheduled_time)
    curr_min = parse_hhmm_to_minutes(current_time)

    if window_minutes < 5 or window_minutes > 180:
        raise ValueError("視窗時間必須介於 5 至 180 分鐘")

    # Compute shortest signed difference accounting for midnight wrap-around
    diff = curr_min - sched_min
    if diff > 720:
        diff -= 1440
    elif diff < -720:
        diff += 1440

    if already_taken_today:
        return DoseWindowResult(
            allowed_to_unlock=False,
            status="already_taken",
            minutes_diff=diff,
        )

    # Allow unlocking from 10 minutes before scheduled time up to +window_minutes after
    if -10 <= diff <= window_minutes:
        return DoseWindowResult(
            allowed_to_unlock=True,
            status="open_window",
            minutes_diff=diff,
        )

    return DoseWindowResult(
        allowed_to_unlock=False,
        status="outside_window",
        minutes_diff=diff,
    )


def calculate_adherence_rate(total_scheduled: int, taken_count: int) -> float:
    """Calculate medication adherence percentage (0.0 .. 100.0) rounded to 1 decimal."""
    if isinstance(total_scheduled, bool) or isinstance(taken_count, bool):
        raise ValueError("次數不可為布林值")
    if not isinstance(total_scheduled, int) or not isinstance(taken_count, int):
        raise ValueError("排程總次數與已服藥次數必須為整數")
    if total_scheduled < 0 or taken_count < 0:
        raise ValueError("次數不可為負數")
    if taken_count > total_scheduled:
        raise ValueError("已服藥次數不可大於排程總次數")
    if total_scheduled == 0:
        return 0.0
    return round((taken_count / total_scheduled) * 100.0, 1)
