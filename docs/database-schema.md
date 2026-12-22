# Database Schema

Migrations are managed via Alembic (`backend/migrations/`).

## Tables (11 Core Entities)

1. `users`: Operator accounts (`id`, `username`, `email`, `full_name`, `hashed_password` via bcrypt, `role` [`ADMIN`, `ENGINEER`, `VIEWER`], `is_active`, timestamps).
2. `transformers`: Asset definitions and configurable thresholds (`transformer_code`, `nominal_primary_voltage`, `nominal_secondary_voltage`, voltage/temperature warning & critical limits).
3. `devices`: Registered ESP32 and LoRa nodes (`device_code`, `transformer_id` FK, `firmware_version`, `lora_module_id`, `status`, `last_heartbeat_at`, `last_packet_at`, `packet_count`, `packet_loss_count`, `last_rssi`, `last_snr`).
4. `sensors`: Sensor registry (`T1..T4`, `V1`) with `calibration_offset`, `calibration_scale`, thresholds, `last_reading_value`, `max_recorded_value`, `status`.
5. `telemetry_readings`: Indexed time-series readings (`(transformer_id, timestamp_utc)`, `(data_source, timestamp_utc)`), unique `message_id` for deduplication, `voltage_secondary_v`, `voltage_primary_est_v`, `t1_c..t4_c`, `avg_temp_c`, `max_temp_c`, `max_temp_sensor`, `rssi`, `snr`.
6. `transformer_health_history`: Calculated health score snapshots (`overall_score`, `condition`, `category`, subsystem scores, `explanation`).
7. `alerts`: Deduplicated fault alerts (`alert_code`, `category`, `severity`, `status`, `occurrence_count`, `acknowledged_by` FK, `acknowledged_at`, `resolved_at`).
8. `predictions`: Explainable AI and rule-based anomaly predictions (`inference_engine`, `is_ml_model_used`, `data_sufficiency`, `risk_level`, `risk_score`, `detected_anomalies_json`, `reasoning`, `recommended_action`).
9. `maintenance_records`: Scheduled and completed maintenance records per transformer.
10. `system_settings`: Key-value system configuration (`display_timezone`, `telemetry_retention_days`, timeouts).
11. `audit_logs`: Immutable record of logins, failed logins, config edits, simulation controls, device changes, and alert acknowledgements.
