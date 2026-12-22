import json
import math
import statistics
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional

from app.models.device import Device
from app.models.telemetry import TelemetryReading
from app.models.transformer import Transformer


@dataclass
class HealthEvaluationResult:
    overall_score: float
    condition: str  # NORMAL | WARNING | CRITICAL | OFFLINE
    category: str  # Excellent | Good | Warning | Critical | Severe
    voltage_score: float
    thermal_score: float
    sensor_score: float
    communication_score: float
    trend_score: float
    fault_risk_level: str  # Low | Moderate | High | Critical
    explanation: str
    factors: List[str]


class HealthScoringService:
    """Transparent, configurable transformer health scoring algorithm."""

    @staticmethod
    def categorize(score: float) -> str:
        if score >= 90.0:
            return "Excellent"
        if score >= 75.0:
            return "Good"
        if score >= 50.0:
            return "Warning"
        if score >= 25.0:
            return "Critical"
        return "Severe"

    @classmethod
    def evaluate(
        cls,
        transformer: Transformer,
        reading: TelemetryReading,
        recent_readings: List[TelemetryReading],
        device: Optional[Device],
        now_utc: Optional[datetime] = None,
    ) -> HealthEvaluationResult:
        now = now_utc or datetime.now(timezone.utc)
        factors: List[str] = []

        temps = {
            "T1": reading.t1_c,
            "T2": reading.t2_c,
            "T3": reading.t3_c,
            "T4": reading.t4_c,
        }
        valid_temps = {k: v for k, v in temps.items() if v is not None}
        missing_temp_sensors = [k for k, v in temps.items() if v is None]

        # 1. Sensor availability score (5 sensors total: T1..T4 + V1)
        available_sensors = len(valid_temps) + (1 if reading.voltage_secondary_v is not None else 0)
        sensor_score = round((available_sensors / 5.0) * 100.0, 1)
        if missing_temp_sensors:
            factors.append(
                f"Temperature sensor(s) {', '.join(missing_temp_sensors)} reported no data (offline/disconnected)."
            )
        if reading.voltage_secondary_v is None:
            factors.append("Voltage sensor V1 reported no data (offline/disconnected).")

        # If all sensors are offline, return OFFLINE state cleanly
        if available_sensors == 0:
            return HealthEvaluationResult(
                overall_score=0.0,
                condition="OFFLINE",
                category="Severe",
                voltage_score=0.0,
                thermal_score=0.0,
                sensor_score=0.0,
                communication_score=0.0,
                trend_score=0.0,
                fault_risk_level="Critical",
                explanation="All transformer sensors are offline or returning no data.",
                factors=factors,
            )

        # 2. Thermal condition score (35%)
        thermal_score = 100.0
        has_critical_temp = False
        has_warning_temp = False
        if not valid_temps:
            thermal_score = 0.0
        else:
            max_sensor = max(valid_temps, key=lambda k: valid_temps[k])
            max_temp = valid_temps[max_sensor]
            min_temp = min(valid_temps.values())
            spread = max_temp - min_temp

            if max_temp >= transformer.temp_critical_c:
                has_critical_temp = True
                overshoot = max_temp - transformer.temp_critical_c
                thermal_score = max(0.0, 40.0 - overshoot * 4.0)
                factors.append(
                    f"Temperature Sensor {max_sensor} ({max_temp:.1f}°C) exceeded its critical threshold ({transformer.temp_critical_c:.1f}°C)."
                )
            elif max_temp >= transformer.temp_warning_c:
                has_warning_temp = True
                ratio = (max_temp - transformer.temp_warning_c) / max(
                    1.0, transformer.temp_critical_c - transformer.temp_warning_c
                )
                thermal_score = max(45.0, 82.0 - ratio * 37.0)
                factors.append(
                    f"Temperature Sensor {max_sensor} ({max_temp:.1f}°C) exceeded its configured warning threshold ({transformer.temp_warning_c:.1f}°C)."
                )
            elif max_temp >= transformer.temp_warning_c - 8.0:
                thermal_score = 92.0

            if spread >= transformer.temp_differential_warning_c:
                thermal_score = max(0.0, thermal_score - 15.0)
                factors.append(
                    f"Thermal imbalance across sensors ({spread:.1f}°C differential exceeds {transformer.temp_differential_warning_c:.1f}°C limit)."
                )

        # 3. Voltage stability score (25%)
        voltage_score = 100.0
        has_critical_voltage = False
        has_warning_voltage = False
        v = reading.voltage_secondary_v
        if v is None:
            voltage_score = 0.0
        else:
            if v < transformer.voltage_critical_min_v or v > transformer.voltage_critical_max_v:
                has_critical_voltage = True
                dist = (
                    transformer.voltage_critical_min_v - v
                    if v < transformer.voltage_critical_min_v
                    else v - transformer.voltage_critical_max_v
                )
                voltage_score = max(0.0, 35.0 - dist * 25.0)
                direction = "undervoltage" if v < transformer.voltage_critical_min_v else "overvoltage"
                factors.append(
                    f"Critical secondary {direction}: measured {v:.2f}V (nominal {transformer.nominal_secondary_voltage:.1f}V)."
                )
            elif v < transformer.voltage_min_v or v > transformer.voltage_max_v:
                has_warning_voltage = True
                voltage_score = 68.0
                direction = "undervoltage" if v < transformer.voltage_min_v else "overvoltage"
                factors.append(
                    f"Secondary {direction} warning: measured {v:.2f}V outside normal band [{transformer.voltage_min_v:.1f}V, {transformer.voltage_max_v:.1f}V]."
                )
            else:
                dev = abs(v - transformer.nominal_secondary_voltage)
                half_band = max(0.1, (transformer.voltage_max_v - transformer.voltage_min_v) / 2.0)
                voltage_score = max(80.0, 100.0 - (dev / half_band) * 18.0)

            recent_v = [
                r.voltage_secondary_v
                for r in recent_readings[-10:]
                if r.voltage_secondary_v is not None
            ]
            if len(recent_v) >= 4:
                v_std = statistics.pstdev(recent_v)
                if v_std >= 0.25:
                    voltage_score = max(0.0, voltage_score - min(25.0, v_std * 40.0))
                    factors.append(
                        f"Elevated secondary voltage fluctuation (std dev {v_std:.2f}V over last {len(recent_v)} readings)."
                    )

        # 4. Communication condition score (15%)
        communication_score = 100.0
        if device is None or not device.is_enabled or device.status == "OFFLINE":
            communication_score = 20.0
            factors.append("ESP32 / LoRa communication link is offline or disabled.")
        else:
            ts = reading.timestamp_utc
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            age_sec = max(0.0, (now - ts).total_seconds())
            if age_sec > 60:
                communication_score -= min(40.0, (age_sec - 60) * 0.5)
                factors.append(f"Telemetry packet age is {int(age_sec)}s.")
            if reading.rssi is not None and reading.rssi < -105.0:
                communication_score = max(25.0, communication_score - 25.0)
                factors.append(f"Weak LoRa RSSI signal ({reading.rssi:.1f} dBm).")
            if reading.snr is not None and reading.snr < 0.0:
                communication_score = max(25.0, communication_score - 15.0)
                factors.append(f"Low LoRa SNR ({reading.snr:.1f} dB).")

        # 5. Trend condition score (10%)
        trend_score = 100.0
        recent_max_temps = [
            r.max_temp_c for r in recent_readings[-6:] if r.max_temp_c is not None
        ]
        if len(recent_max_temps) >= 3:
            temp_rise = recent_max_temps[-1] - recent_max_temps[0]
            if temp_rise >= 6.0:
                trend_score = max(20.0, 100.0 - temp_rise * 7.0)
                factors.append(
                    f"Rapid temperature rise of +{temp_rise:.1f}°C observed over last {len(recent_max_temps)} readings."
                )
            elif temp_rise >= 3.0:
                trend_score = 80.0
                factors.append(
                    f"Gradual upward thermal trend (+{temp_rise:.1f}°C over last {len(recent_max_temps)} readings)."
                )

        overall_score = round(
            max(
                0.0,
                min(
                    100.0,
                    0.35 * thermal_score
                    + 0.25 * voltage_score
                    + 0.15 * sensor_score
                    + 0.15 * communication_score
                    + 0.10 * trend_score,
                ),
            ),
            1,
        )
        category = cls.categorize(overall_score)

        if has_critical_temp or has_critical_voltage or overall_score < 50.0:
            condition = "CRITICAL"
            fault_risk = "Critical" if overall_score < 35.0 else "High"
        elif (
            has_warning_temp
            or has_warning_voltage
            or missing_temp_sensors
            or reading.voltage_secondary_v is None
            or overall_score < 75.0
        ):
            condition = "WARNING"
            fault_risk = "Moderate" if overall_score >= 60.0 else "High"
        else:
            condition = "NORMAL"
            fault_risk = "Low" if overall_score >= 88.0 else "Moderate"

        if not factors:
            explanation = (
                "Transformer health is optimal. All four temperature channels, secondary voltage, "
                "sensor availability, and LoRa communication metrics are within normal thresholds."
            )
        else:
            explanation = "Transformer health score reflects: " + " ".join(factors)

        return HealthEvaluationResult(
            overall_score=overall_score,
            condition=condition,
            category=category,
            voltage_score=round(voltage_score, 1),
            thermal_score=round(thermal_score, 1),
            sensor_score=round(sensor_score, 1),
            communication_score=round(communication_score, 1),
            trend_score=round(trend_score, 1),
            fault_risk_level=fault_risk,
            explanation=explanation,
            factors=factors,
        )
