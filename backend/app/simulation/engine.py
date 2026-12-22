import random
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.alert import Alert
from app.models.device import Device
from app.models.health import TransformerHealthHistory
from app.models.prediction import Prediction
from app.models.telemetry import TelemetryReading
from app.models.transformer import Transformer
from app.schemas.simulation import SimulationScenario, SimulationStatusResponse
from app.schemas.telemetry import CommunicationPayload, TelemetryIngestRequest, TemperaturesPayload
from app.services.alert_service import AlertService
from app.services.telemetry_pipeline import TelemetryPipelineService
from app.services.websocket_manager import ws_manager

logger = get_logger(__name__)


class SimulationEngine:
    """Generates realistic transformer telemetry across 7 fault & operating scenarios."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.running: bool = False
        self.scenario: SimulationScenario = "normal"
        self.speed: float = 1.0
        self.transformer_code: str = "TR-001"
        self.tick_count: int = 0
        self.last_tick_at: Optional[str] = None
        self._rng = random.Random(42)
        self._base_temps = [35.0, 37.2, 36.1, 30.8]
        self._voltage = 6.02

    def _build_payload(self, tick: int) -> Optional[TelemetryIngestRequest]:
        now = datetime.now(timezone.utc)
        noise = lambda amp: self._rng.uniform(-amp, amp)

        if self.scenario == "normal":
            t1 = 36.5 + noise(0.8)
            t2 = 38.4 + noise(0.9)
            t3 = 37.1 + noise(0.7)
            t4 = 31.2 + noise(0.5)
            v = 6.02 + noise(0.08)
            rssi = -74.0 + noise(2.5)
            snr = 8.5 + noise(0.6)
        elif self.scenario == "overheating":
            # Gradual realistic climb: crosses 55°C warning around tick 4, 70°C critical around tick 9
            ramp = min(40.0, tick * 4.2)
            t1 = 39.0 + ramp * 0.75 + noise(0.6)
            t2 = 41.0 + ramp + noise(0.7)
            t3 = 38.5 + ramp * 0.85 + noise(0.6)
            t4 = 32.0 + ramp * 0.25 + noise(0.4)
            v = 5.95 + noise(0.1)
            rssi = -76.0 + noise(2.0)
            snr = 8.0 + noise(0.5)
        elif self.scenario == "overvoltage":
            t1 = 41.0 + min(8.0, tick * 0.6) + noise(0.5)
            t2 = 43.0 + min(8.0, tick * 0.6) + noise(0.5)
            t3 = 40.5 + noise(0.5)
            t4 = 32.0 + noise(0.3)
            v = min(7.45, 6.45 + tick * 0.14) + noise(0.05)
            rssi = -75.0 + noise(2.0)
            snr = 8.2 + noise(0.5)
        elif self.scenario == "undervoltage":
            t1 = 37.0 + noise(0.5)
            t2 = 38.5 + noise(0.5)
            t3 = 37.2 + noise(0.5)
            t4 = 31.0 + noise(0.4)
            v = max(4.55, 5.55 - tick * 0.14) + noise(0.05)
            rssi = -78.0 + noise(2.0)
            snr = 7.5 + noise(0.6)
        elif self.scenario == "sensor_failure":
            t1 = 37.2 + noise(0.6)
            t2 = 39.1 + noise(0.6)
            t3 = None  # Simulated disconnected winding/enclosure sensor
            t4 = None if tick >= 3 else 31.4 + noise(0.4)
            v = 6.01 + noise(0.07)
            rssi = -77.0 + noise(2.0)
            snr = 8.0 + noise(0.5)
        elif self.scenario == "communication_failure":
            if tick >= 3:
                # Simulated LoRa/ESP32 blackout -> do not send packet, trigger offline alert once
                return None
            t1 = 36.8 + noise(0.5)
            t2 = 38.5 + noise(0.5)
            t3 = 37.0 + noise(0.5)
            t4 = 31.5 + noise(0.4)
            v = 6.0 + noise(0.06)
            rssi = -115.0 - tick * 2.5
            snr = -2.5 - tick * 1.2
        else:  # multiple_abnormal
            ramp = min(35.0, tick * 3.8)
            t1 = 42.0 + ramp * 0.8 + noise(0.8)
            t2 = 44.0 + ramp + noise(0.8)
            t3 = 40.0 + ramp * 0.7 + noise(0.7)
            t4 = None if tick >= 4 else 33.0 + noise(0.5)
            v = 6.75 + (0.45 if tick % 2 == 0 else -0.4) + noise(0.08)
            rssi = -114.0 + noise(2.0)
            snr = -1.5 + noise(0.5)

        return TelemetryIngestRequest(
            transformer_id=self.transformer_code,
            device_id="ESP32-001",
            message_id=f"sim-{uuid.uuid4().hex[:12]}",
            timestamp=now,
            voltage=round(v, 3) if v is not None else None,
            temperatures=TemperaturesPayload(
                T1=round(t1, 2) if t1 is not None else None,
                T2=round(t2, 2) if t2 is not None else None,
                T3=round(t3, 2) if t3 is not None else None,
                T4=round(t4, 2) if t4 is not None else None,
            ),
            communication=CommunicationPayload(
                protocol="LoRa",
                rssi=round(rssi, 1),
                snr=round(snr, 1),
            ),
        )

    def step_once(self, db: Optional[Session] = None) -> None:
        owns = db is None
        session = db or SessionLocal()
        try:
            with self._lock:
                self.tick_count += 1
                tick = self.tick_count
                self.last_tick_at = datetime.now(timezone.utc).isoformat()
                payload = self._build_payload(tick)

            if payload is None:
                # Communication failure blackout tick
                tr = (
                    session.query(Transformer)
                    .filter(Transformer.transformer_code == self.transformer_code)
                    .first()
                )
                dev = (
                    session.query(Device)
                    .filter(Device.device_code == "ESP32-001")
                    .first()
                )
                if tr and dev:
                    dev.status = "OFFLINE"
                    dev.packet_loss_count += 1
                    session.commit()
                    AlertService.trigger_device_offline_alert(
                        session,
                        tr,
                        dev,
                        data_source="SIMULATION",
                        reason="Simulated LoRa / ESP32 communication interruption: packets timed out.",
                        category="LORA_COMMUNICATION_FAILURE",
                    )
                    ws_manager.broadcast_from_thread(
                        {
                            "event": "communication_interruption",
                            "data_source": "SIMULATION",
                            "device_code": dev.device_code,
                            "status": "OFFLINE",
                        }
                    )
                return

            TelemetryPipelineService.process_telemetry(
                session, payload, data_source="SIMULATION", broadcast=True
            )
        except Exception as exc:
            logger.error("Simulation tick failed", extra={"extra_data": {"error": str(exc)}})
        finally:
            if owns:
                session.close()

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self.step_once()
            interval = max(0.3, 2.0 / max(0.25, self.speed))
            self._stop_event.wait(interval)

    def start(
        self,
        scenario: SimulationScenario = "normal",
        speed: float = 1.0,
        transformer_code: str = "TR-001",
    ) -> SimulationStatusResponse:
        with self._lock:
            self.scenario = scenario
            self.speed = speed
            self.transformer_code = transformer_code
            if not self.running:
                self._stop_event.clear()
                self.running = True
                self._thread = threading.Thread(target=self._run_loop, daemon=True, name="sim-engine")
                self._thread.start()
        # Generate an immediate first tick if starting fresh so UI updates immediately
        if self.tick_count == 0:
            self.step_once()
        return self.status()

    def stop(self, db: Optional[Session] = None) -> SimulationStatusResponse:
        with self._lock:
            self.running = False
            self._stop_event.set()
            thread = self._thread
            self._thread = None
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        return self.status(db=db)

    def reset(self, db: Optional[Session] = None) -> SimulationStatusResponse:
        self.stop()
        with self._lock:
            self.tick_count = 0
            self.last_tick_at = None
            self.scenario = "normal"

        owns = db is None
        session = db or SessionLocal()
        try:
            session.query(Alert).filter(Alert.data_source == "SIMULATION").delete()
            session.query(Prediction).filter(Prediction.data_source == "SIMULATION").delete()
            session.query(TransformerHealthHistory).filter(
                TransformerHealthHistory.data_source == "SIMULATION"
            ).delete()
            session.query(TelemetryReading).filter(
                TelemetryReading.data_source == "SIMULATION"
            ).delete()
            session.commit()
        finally:
            if owns:
                session.close()
        return self.status()

    def status(self, db: Optional[Session] = None) -> SimulationStatusResponse:
        mode = "SIMULATION MODE" if self.running else "DISCONNECTED"
        if not self.running:
            owns = db is None
            session = db or SessionLocal()
            try:
                dev = (
                    session.query(Device)
                    .filter(Device.device_code == "ESP32-001")
                    .first()
                )
                hw_latest = (
                    session.query(TelemetryReading)
                    .filter(TelemetryReading.data_source == "HARDWARE")
                    .first()
                )
                if dev and dev.status == "ONLINE" and hw_latest is not None:
                    mode = "LIVE HARDWARE"
            finally:
                if owns:
                    session.close()

        return SimulationStatusResponse(
            running=self.running,
            scenario=self.scenario,
            speed=self.speed,
            tick_count=self.tick_count,
            last_tick_at=self.last_tick_at,
            transformer_code=self.transformer_code,
            mode=mode,
        )


simulation_engine = SimulationEngine()
