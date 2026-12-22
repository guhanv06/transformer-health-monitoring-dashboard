import statistics
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional

import numpy as np
from sklearn.ensemble import IsolationForest

from app.models.device import Device
from app.models.telemetry import TelemetryReading
from app.models.transformer import Transformer


@dataclass
class PredictionResult:
    inference_engine: str
    is_ml_model_used: bool
    data_sufficiency: str  # SUFFICIENT | INSUFFICIENT_DATA
    risk_level: str  # Low | Moderate | High | Critical
    risk_score: float
    detected_anomalies: List[str]
    contributing_sensors: List[str]
    reasoning: str
    recommended_action: str
    model_version: str


class BaseInferenceEngine(ABC):
    """Modular base interface so trained ML models can drop into the pipeline."""

    @abstractmethod
    def analyze(
        self,
        transformer: Transformer,
        reading: TelemetryReading,
        recent_readings: List[TelemetryReading],
        device: Optional[Device],
    ) -> PredictionResult:
        raise NotImplementedError


class RuleBasedAnomalyEngine(BaseInferenceEngine):
    """Deterministic, explainable rule-based anomaly detection baseline."""

    VERSION = "rule-based-v1.0.0"

    def analyze(
        self,
        transformer: Transformer,
        reading: TelemetryReading,
        recent_readings: List[TelemetryReading],
        device: Optional[Device],
    ) -> PredictionResult:
        anomalies: List[str] = []
        sensors: List[str] = []
        actions: List[str] = []
        risk_points = 0.0

        temps = {
            "T1": reading.t1_c,
            "T2": reading.t2_c,
            "T3": reading.t3_c,
            "T4": reading.t4_c,
        }
        valid_temps = {k: v for k, v in temps.items() if v is not None}
        missing_temps = [k for k, v in temps.items() if v is None]

        # A. Temperature Anomaly Detection
        for code, val in valid_temps.items():
            if val >= transformer.temp_critical_c:
                anomalies.append(f"Critical Overheating ({code}: {val:.1f}°C)")
                sensors.append(code)
                risk_points += 40.0
                actions.append(
                    f"Temperature Sensor {code} has reached critical level ({val:.1f}°C). "
                    "Reduce transformer load immediately and inspect cooling/ventilation."
                )
            elif val >= transformer.temp_warning_c:
                anomalies.append(f"High Temperature Warning ({code}: {val:.1f}°C)")
                sensors.append(code)
                risk_points += 22.0
                actions.append(
                    f"Temperature Sensor {code} is elevated ({val:.1f}°C). "
                    "Inspect the corresponding transformer zone and verify cooling conditions."
                )

        if len(valid_temps) >= 2:
            max_k = max(valid_temps, key=lambda k: valid_temps[k])
            min_k = min(valid_temps, key=lambda k: valid_temps[k])
            diff = valid_temps[max_k] - valid_temps[min_k]
            if diff >= transformer.temp_differential_warning_c:
                anomalies.append(
                    f"Inter-Sensor Thermal Imbalance ({max_k}-{min_k} Δ={diff:.1f}°C)"
                )
                sensors.extend([max_k, min_k])
                risk_points += 18.0
                actions.append(
                    f"Unusual {diff:.1f}°C differential between {max_k} and {min_k}. "
                    "Check for localized hotspot, loose terminal, or blocked airflow."
                )

        # Sudden rise & sustained upward trend per sensor
        history_with_current = recent_readings + [reading]
        for code, attr in [("T1", "t1_c"), ("T2", "t2_c"), ("T3", "t3_c"), ("T4", "t4_c")]:
            series = [getattr(r, attr) for r in history_with_current[-6:] if getattr(r, attr) is not None]
            if len(series) >= 2:
                step_delta = series[-1] - series[-2]
                if step_delta >= 3.5:
                    anomalies.append(f"Sudden Temperature Spike ({code}: +{step_delta:.1f}°C)")
                    sensors.append(code)
                    risk_points += 22.0
                    actions.append(
                        f"Temperature Sensor {code} rose sharply (+{step_delta:.1f}°C). "
                        "Inspect for sudden overload or contact fault."
                    )
            if len(series) >= 4:
                total_rise = series[-1] - series[0]
                is_rising = all(series[i] <= series[i + 1] + 0.1 for i in range(len(series) - 1))
                if is_rising and total_rise >= 3.0:
                    anomalies.append(f"Sustained Temperature Increase ({code}: +{total_rise:.1f}°C)")
                    sensors.append(code)
                    risk_points += 16.0
                    actions.append(
                        f"Temperature Sensor {code} is showing a sustained increase (+{total_rise:.1f}°C). "
                        "Inspect the corresponding transformer area and verify cooling conditions."
                    )

        # B. Voltage Anomaly Detection
        v = reading.voltage_secondary_v
        has_voltage_anomaly = False
        if v is None:
            anomalies.append("Voltage Sensor Offline (V1)")
            sensors.append("V1")
            risk_points += 25.0
            actions.append(
                "Voltage Sensor V1 has stopped reporting data. Inspect ZMPT101B wiring and ESP32 ADC input."
            )
        else:
            if v > transformer.voltage_critical_max_v:
                has_voltage_anomaly = True
                anomalies.append(f"Critical Overvoltage (V1: {v:.2f}V secondary)")
                sensors.append("V1")
                risk_points += 38.0
                actions.append(
                    f"Critical secondary overvoltage ({v:.2f}V). Inspect primary supply tap and surge protection."
                )
            elif v > transformer.voltage_max_v:
                has_voltage_anomaly = True
                anomalies.append(f"Overvoltage Warning (V1: {v:.2f}V secondary)")
                sensors.append("V1")
                risk_points += 20.0
                actions.append(
                    f"Secondary overvoltage detected ({v:.2f}V). Monitor primary supply regulation."
                )
            elif v < transformer.voltage_critical_min_v:
                has_voltage_anomaly = True
                anomalies.append(f"Critical Undervoltage (V1: {v:.2f}V secondary)")
                sensors.append("V1")
                risk_points += 35.0
                actions.append(
                    f"Critical secondary undervoltage ({v:.2f}V). Inspect feeder supply and transformer connections."
                )
            elif v < transformer.voltage_min_v:
                has_voltage_anomaly = True
                anomalies.append(f"Undervoltage Warning (V1: {v:.2f}V secondary)")
                sensors.append("V1")
                risk_points += 18.0
                actions.append(
                    f"Secondary undervoltage detected ({v:.2f}V). Check input supply and load balance."
                )

            v_series = [
                r.voltage_secondary_v
                for r in history_with_current[-8:]
                if r.voltage_secondary_v is not None
            ]
            if len(v_series) >= 4:
                v_std = statistics.pstdev(v_series)
                if v_std >= 0.25:
                    has_voltage_anomaly = True
                    anomalies.append(f"Voltage Fluctuation Instability (σ={v_std:.2f}V)")
                    sensors.append("V1")
                    risk_points += 20.0
                    actions.append(
                        "Repeated voltage fluctuations detected. Inspect the input supply and transformer connections."
                    )
                out_of_band = sum(
                    1
                    for val in v_series[-4:]
                    if val < transformer.voltage_min_v or val > transformer.voltage_max_v
                )
                if out_of_band >= 4:
                    anomalies.append("Sustained Voltage Deviation (4+ consecutive intervals)")
                    sensors.append("V1")
                    risk_points += 15.0

        # C. Multi-Sensor Stress Correlation
        if valid_temps and max(valid_temps.values()) >= (transformer.temp_warning_c - 5.0) and has_voltage_anomaly:
            anomalies.append("Multi-Sensor Compound Stress (Thermal + Voltage Excursion)")
            risk_points += 15.0
            actions.append(
                "Simultaneous thermal elevation and voltage excursion indicate compound electrical-thermal stress. Schedule immediate inspection."
            )

        # Missing sensors
        for ms in missing_temps:
            anomalies.append(f"Temperature Sensor Failure ({ms} No Data)")
            sensors.append(ms)
            risk_points += 12.0
            actions.append(
                f"Sensor {ms} has stopped reporting data. Inspect sensor wiring and communication."
            )

        # Deduplicate preserving order
        unique_sensors = list(dict.fromkeys(sensors))
        unique_anomalies = list(dict.fromkeys(anomalies))
        unique_actions = list(dict.fromkeys(actions))

        data_sufficiency = "SUFFICIENT" if len(history_with_current) >= 5 else "INSUFFICIENT_DATA"
        risk_score = round(min(100.0, risk_points), 1)

        if risk_score >= 70.0:
            risk_level = "Critical"
        elif risk_score >= 45.0:
            risk_level = "High"
        elif risk_score >= 20.0:
            risk_level = "Moderate"
        else:
            risk_level = "Low"

        if not unique_anomalies:
            if data_sufficiency == "INSUFFICIENT_DATA":
                reasoning = (
                    f"Insufficient historical data ({len(history_with_current)}/5 minimum readings) for trend analysis. "
                    "Single-point threshold checks show normal operating bounds."
                )
            else:
                reasoning = (
                    "Rule-based anomaly analysis found no abnormal temperature, voltage, or multi-sensor stress patterns."
                )
            recommended_action = "Continue routine automated monitoring; no maintenance intervention required."
        else:
            reasoning = (
                f"Rule-based anomaly engine detected {len(unique_anomalies)} pattern(s): "
                + "; ".join(unique_anomalies)
                + "."
            )
            if data_sufficiency == "INSUFFICIENT_DATA":
                reasoning += f" (Note: limited historical baseline of {len(history_with_current)} readings.)"
            recommended_action = " ".join(unique_actions)

        return PredictionResult(
            inference_engine="RULE_BASED_V1",
            is_ml_model_used=False,
            data_sufficiency=data_sufficiency,
            risk_level=risk_level,
            risk_score=risk_score,
            detected_anomalies=unique_anomalies,
            contributing_sensors=unique_sensors,
            reasoning=reasoning,
            recommended_action=recommended_action,
            model_version=self.VERSION,
        )


class HybridScikitLearnEngine(BaseInferenceEngine):
    """Combines explainable rules with Scikit-learn IsolationForest when >= 30 baseline samples exist."""

    MIN_ML_SAMPLES = 30
    VERSION = "hybrid-rule-if-v1.0.0"

    def __init__(self) -> None:
        self._rule_engine = RuleBasedAnomalyEngine()

    def analyze(
        self,
        transformer: Transformer,
        reading: TelemetryReading,
        recent_readings: List[TelemetryReading],
        device: Optional[Device],
    ) -> PredictionResult:
        base = self._rule_engine.analyze(transformer, reading, recent_readings, device)

        if len(recent_readings) < self.MIN_ML_SAMPLES:
            return base

        # Build feature vectors [voltage, t1, t2, t3, t4] for complete samples
        feature_rows: List[List[float]] = []
        for r in recent_readings[-120:]:
            if (
                r.voltage_secondary_v is not None
                and r.t1_c is not None
                and r.t2_c is not None
                and r.t3_c is not None
                and r.t4_c is not None
            ):
                feature_rows.append(
                    [r.voltage_secondary_v, r.t1_c, r.t2_c, r.t3_c, r.t4_c]
                )

        if (
            len(feature_rows) < self.MIN_ML_SAMPLES
            or reading.voltage_secondary_v is None
            or reading.t1_c is None
            or reading.t2_c is None
            or reading.t3_c is None
            or reading.t4_c is None
        ):
            return base

        X_train = np.array(feature_rows, dtype=float)
        X_curr = np.array(
            [[reading.voltage_secondary_v, reading.t1_c, reading.t2_c, reading.t3_c, reading.t4_c]],
            dtype=float,
        )

        # Fit unsupervised IsolationForest on recent operating baseline
        model = IsolationForest(
            n_estimators=60,
            contamination=0.05,
            random_state=42,
        )
        model.fit(X_train)
        pred = int(model.predict(X_curr)[0])  # -1 = anomaly, 1 = normal
        decision_val = float(model.decision_function(X_curr)[0])

        anomalies = list(base.detected_anomalies)
        risk_score = base.risk_score
        reasoning = base.reasoning

        if pred == -1:
            anomalies.append(
                f"Scikit-Learn IsolationForest Multivariate Outlier (score={decision_val:.3f})"
            )
            risk_score = min(100.0, round(risk_score + 18.0, 1))
            reasoning += (
                f" Additionally, the unsupervised Scikit-learn IsolationForest model (trained on {len(feature_rows)} "
                f"recent samples) flagged this multi-sensor operating vector as statistically anomalous (decision={decision_val:.3f})."
            )
        else:
            reasoning += (
                f" Unsupervised Scikit-learn IsolationForest ({len(feature_rows)} samples) "
                f"classified the multivariate vector within baseline distribution (decision={decision_val:.3f})."
            )

        if risk_score >= 70.0:
            risk_level = "Critical"
        elif risk_score >= 45.0:
            risk_level = "High"
        elif risk_score >= 20.0:
            risk_level = "Moderate"
        else:
            risk_level = "Low"

        return PredictionResult(
            inference_engine="HYBRID_RULE_AND_SKLEARN_IF",
            is_ml_model_used=True,
            data_sufficiency="SUFFICIENT",
            risk_level=risk_level,
            risk_score=risk_score,
            detected_anomalies=list(dict.fromkeys(anomalies)),
            contributing_sensors=base.contributing_sensors,
            reasoning=reasoning,
            recommended_action=base.recommended_action,
            model_version=self.VERSION,
        )
