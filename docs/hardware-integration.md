# Hardware Integration Guide (ESP32 & LoRa)

## 1. Transformer & Voltage Measurement Contract

This platform monitors a **single-phase 230V AC to 6V AC step-down distribution transformer**.

- **Important Calibration Rule**: The voltage sensor (`V1`, e.g., ZMPT101B) measures the **6V AC secondary winding**. Always transmit the calibrated secondary RMS voltage (e.g., `6.08`) in the `voltage` field. Never label or transmit the 6V reading as `230.0`.
- The backend stores `voltage_secondary_v` as the primary measured truth and computes `voltage_primary_est_v` separately from the transformer's configured nominal ratio (`230 / 6`).

## 2. MQTT Integration

- **Topic**: `transformer/{transformer_id}/telemetry` (e.g., `transformer/TR-001/telemetry`)
- **QoS**: `1`
- **Payload Format (JSON)**:

```json
{
  "transformer_id": "TR-001",
  "device_id": "ESP32-001",
  "message_id": "esp32-001-seq-1042",
  "timestamp": "2026-12-22T10:30:00Z",
  "voltage": 6.10,
  "temperatures": {
    "T1": 32.5,
    "T2": 34.2,
    "T3": 33.8,
    "T4": 31.9
  },
  "communication": {
    "protocol": "LoRa",
    "rssi": -75,
    "snr": 8.5
  }
}
```

### Handling Disconnected Sensors
If a temperature probe (e.g., `T3`) or voltage channel fails on the ESP32, transmit `null` for that field rather than `0` or `-127`:

```json
"temperatures": { "T1": 33.1, "T2": 34.0, "T3": null, "T4": 31.2 }
```

## 3. REST Fallback Integration

When MQTT is unavailable, the ESP32 or LoRa gateway can POST directly to the backend:

```bash
curl -X POST http://localhost:8000/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -H "X-Device-Key: dev-esp32-lora-ingestion-key-change-in-prod" \
  -d '{
    "transformer_id": "TR-001",
    "device_id": "ESP32-001",
    "message_id": "esp32-rest-001",
    "timestamp": "2026-12-22T10:30:00Z",
    "voltage": 6.08,
    "temperatures": {"T1": 32.5, "T2": 34.2, "T3": 33.8, "T4": 31.9},
    "communication": {"protocol": "LoRa", "rssi": -75, "snr": 8.5}
  }'
```

## 4. Timestamps
All ingested timestamps must be ISO-8601 UTC (`Z` or `+00:00`). The dashboard automatically converts and displays timestamps in `Asia/Kolkata` (`IST`).
