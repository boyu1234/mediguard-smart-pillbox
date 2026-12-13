"""G2 Unit Tests: Core business logic, boundary values, and invalid data handling."""
from __future__ import annotations

import math
import pytest

from backend.services.pillbox_logic import (
    calculate_adherence_rate,
    evaluate_dose_window,
    evaluate_environment_alert,
    evaluate_lid_open,
    parse_hhmm_to_minutes,
    validate_schedule_input,
)


class TestTimeAndScheduleValidation:
    def test_valid_time_parsing(self):
        assert parse_hhmm_to_minutes("00:00") == 0
        assert parse_hhmm_to_minutes("08:30") == 510
        assert parse_hhmm_to_minutes("23:59") == 1439

    @pytest.mark.parametrize("bad_time", ["", "   ", "24:00", "08:60", "8:30", "12-30", "abcd"])
    def test_invalid_time_formats_rejected(self, bad_time: str):
        with pytest.raises(ValueError):
            parse_hhmm_to_minutes(bad_time)

    def test_schedule_input_valid(self):
        result = validate_schedule_input("  降血壓藥 ", " 1 顆 ", "08:00", 30)
        assert result == ("降血壓藥", "1 顆", "08:00", 30)

    def test_schedule_rejects_blank_fields(self):
        with pytest.raises(ValueError, match="藥品名稱不可為空白"):
            validate_schedule_input("   ", "1 顆", "08:00", 30)
        with pytest.raises(ValueError, match="劑量說明不可為空白"):
            validate_schedule_input("維他命", "", "08:00", 30)

    @pytest.mark.parametrize("bad_window", [0, 4, 181, -10, True])
    def test_schedule_rejects_out_of_range_window(self, bad_window):
        with pytest.raises(ValueError):
            validate_schedule_input("降血壓藥", "1 顆", "08:00", bad_window)

    def test_schedule_rejects_duplicate_case_insensitive(self):
        existing = [("08:00", "Norvasc 5mg")]
        with pytest.raises(ValueError, match="重複排程"):
            validate_schedule_input("norvasc 5mg", "1 顆", "08:00", 30, existing_pairs=existing)


class TestEnvironmentAndLidEvaluation:
    def test_normal_storage_environment(self):
        res = evaluate_environment_alert(25.0, 55.0, temp_max=30.0, humidity_max=65.0)
        assert res.alert_level == "normal"
        assert res.reasons == ()

    def test_warning_when_exceeds_threshold(self):
        res = evaluate_environment_alert(31.5, 60.0, temp_max=30.0, humidity_max=65.0)
        assert res.alert_level == "warning"
        assert len(res.reasons) == 1

    def test_critical_when_exceeds_critical_delta(self):
        res = evaluate_environment_alert(35.0, 82.0, temp_max=30.0, humidity_max=65.0)
        assert res.alert_level == "critical"
        assert len(res.reasons) == 2

    @pytest.mark.parametrize(
        "temp,hum",
        [
            (math.nan, 50.0),
            (25.0, math.inf),
            (-5.0, 50.0),    # 超出 DHT11 最低 0°C
            (60.0, 50.0),    # 超出 DHT11 最高 50°C
            (25.0, 10.0),    # 超出 DHT11 最低 20%
            (25.0, 99.0),    # 超出 DHT11 最高 90%
        ],
    )
    def test_corrupted_dht11_readings_raise_value_error(self, temp: float, hum: float):
        with pytest.raises(ValueError):
            evaluate_environment_alert(temp, hum)

    def test_lid_open_detection_and_adc_bounds(self):
        assert evaluate_lid_open(1800, 1800) is True
        assert evaluate_lid_open(1799, 1800) is False
        with pytest.raises(ValueError):
            evaluate_lid_open(-1, 1800)
        with pytest.raises(ValueError):
            evaluate_lid_open(4096, 1800)


class TestDoseWindowAndAdherence:
    def test_unlock_allowed_inside_window(self):
        res = evaluate_dose_window("08:00", "08:15", window_minutes=30, already_taken_today=False)
        assert res.allowed_to_unlock is True
        assert res.status == "open_window"
        assert res.minutes_diff == 15

    def test_anti_double_dosing_blocks_unlock_even_inside_window(self):
        res = evaluate_dose_window("08:00", "08:10", window_minutes=30, already_taken_today=True)
        assert res.allowed_to_unlock is False
        assert res.status == "already_taken"

    def test_midnight_wrap_around_window(self):
        # 23:55 schedule checked at 00:05 (+10 min)
        res = evaluate_dose_window("23:55", "00:05", window_minutes=30, already_taken_today=False)
        assert res.allowed_to_unlock is True
        assert res.minutes_diff == 10

    def test_outside_window_blocked(self):
        res = evaluate_dose_window("08:00", "09:00", window_minutes=30, already_taken_today=False)
        assert res.allowed_to_unlock is False
        assert res.status == "outside_window"

    def test_adherence_rate_calculations(self):
        assert calculate_adherence_rate(0, 0) == 0.0
        assert calculate_adherence_rate(3, 2) == 66.7
        assert calculate_adherence_rate(10, 10) == 100.0
        with pytest.raises(ValueError):
            calculate_adherence_rate(3, 4)
        with pytest.raises(ValueError):
            calculate_adherence_rate(-1, 0)
