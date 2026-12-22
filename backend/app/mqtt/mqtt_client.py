import json
from typing import Any, Dict, Optional

import paho.mqtt.client as mqtt
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.schemas.telemetry import TelemetryIngestRequest
from app.services.telemetry_pipeline import TelemetryPipelineService

logger = get_logger(__name__)


class MQTTIngestor:
    """MQTT subscriber for ESP32 / LoRa gateway telemetry ingestion."""

    def __init__(self) -> None:
        self._client: Optional[mqtt.Client] = None
        self.connected: bool = False
        self.last_error: Optional[str] = None
        self.messages_received: int = 0
        self.messages_rejected: int = 0

    def process_raw_message(
        self, topic: str, payload_bytes: bytes, db: Optional[Session] = None
    ) -> Dict[str, Any]:
        """Parse, validate, and process an incoming MQTT telemetry message."""
        try:
            raw_text = payload_bytes.decode("utf-8")
            raw_json = json.loads(raw_text)
        except Exception as exc:
            self.messages_rejected += 1
            logger.warning("Malformed MQTT JSON payload", extra={"extra_data": {"topic": topic, "error": str(exc)}})
            return {"status": "rejected", "reason": "malformed_json"}

        # If topic is transformer/{transformer_id}/telemetry and payload omits transformer_id, infer it
        parts = topic.strip("/").split("/")
        if "transformer_id" not in raw_json and len(parts) >= 3 and parts[0] == "transformer":
            raw_json["transformer_id"] = parts[1]

        try:
            telemetry_req = TelemetryIngestRequest(**raw_json)
        except ValidationError as exc:
            self.messages_rejected += 1
            logger.warning(
                "Invalid MQTT telemetry payload",
                extra={"extra_data": {"topic": topic, "errors": exc.errors()}},
            )
            return {"status": "rejected", "reason": "validation_error"}

        owns_session = db is None
        session = db or SessionLocal()
        try:
            res = TelemetryPipelineService.process_telemetry(
                session, telemetry_req, data_source="HARDWARE", broadcast=True
            )
            self.messages_received += 1
            return {"status": res.status, "duplicate": res.duplicate, "reading_id": res.reading_id}
        except Exception as exc:
            self.messages_rejected += 1
            logger.error("MQTT pipeline error", extra={"extra_data": {"topic": topic, "error": str(exc)}})
            return {"status": "error", "reason": str(exc)}
        finally:
            if owns_session:
                session.close()

    def start(self) -> None:
        settings = get_settings()
        if not settings.MQTT_ENABLED:
            logger.info("MQTT ingestor disabled by configuration (MQTT_ENABLED=false)")
            return

        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=settings.MQTT_CLIENT_ID,
        )
        if settings.MQTT_USERNAME:
            client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)

        def on_connect(c, userdata, flags, reason_code, properties):
            if reason_code == 0:
                self.connected = True
                self.last_error = None
                c.subscribe(settings.MQTT_TOPIC, qos=1)
                logger.info("Connected to MQTT broker", extra={"extra_data": {"topic": settings.MQTT_TOPIC}})
            else:
                self.connected = False
                self.last_error = f"Connect failed with code {reason_code}"

        def on_disconnect(c, userdata, flags, reason_code, properties):
            self.connected = False
            logger.warning("Disconnected from MQTT broker", extra={"extra_data": {"reason_code": str(reason_code)}})

        def on_message(c, userdata, msg):
            self.process_raw_message(msg.topic, msg.payload)

        client.on_connect = on_connect
        client.on_disconnect = on_disconnect
        client.on_message = on_message
        client.reconnect_delay_set(min_delay=2, max_delay=30)

        try:
            client.connect_async(settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT, keepalive=60)
            client.loop_start()
            self._client = client
        except Exception as exc:
            self.connected = False
            self.last_error = str(exc)
            logger.error("Failed to start MQTT client", extra={"extra_data": {"error": str(exc)}})

    def stop(self) -> None:
        if self._client is not None:
            try:
                self._client.loop_stop()
                self._client.disconnect()
            except Exception:
                pass
            self._client = None
            self.connected = False


mqtt_ingestor = MQTTIngestor()
