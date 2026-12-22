import csv
import io
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.device import Device
from app.models.health import TransformerHealthHistory
from app.models.prediction import Prediction
from app.models.telemetry import TelemetryReading
from app.models.transformer import Transformer

IST = timezone(timedelta(hours=5, minutes=30))


def format_ist(dt: Optional[datetime]) -> str:
    if dt is None:
        return "N/A"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S IST")


class ReportService:
    """Generates dynamic CSV and PDF reports strictly from persisted database records."""

    @staticmethod
    def resolve_period(
        period: str,
        start_utc: Optional[datetime] = None,
        end_utc: Optional[datetime] = None,
    ) -> tuple[datetime, datetime]:
        now = datetime.now(timezone.utc)
        if period == "daily":
            return now - timedelta(days=1), now
        if period == "weekly":
            return now - timedelta(days=7), now
        if period == "monthly":
            return now - timedelta(days=30), now
        # custom
        s = start_utc or (now - timedelta(days=1))
        e = end_utc or now
        if s.tzinfo is None:
            s = s.replace(tzinfo=timezone.utc)
        if e.tzinfo is None:
            e = e.replace(tzinfo=timezone.utc)
        return s, e

    @classmethod
    def build_report_data(
        cls,
        db: Session,
        transformer: Transformer,
        period: str,
        start_utc: Optional[datetime] = None,
        end_utc: Optional[datetime] = None,
        data_source: str = "ALL",
    ) -> Dict[str, Any]:
        s_utc, e_utc = cls.resolve_period(period, start_utc, end_utc)

        rq = db.query(TelemetryReading).filter(
            TelemetryReading.transformer_id == transformer.id,
            TelemetryReading.timestamp_utc >= s_utc,
            TelemetryReading.timestamp_utc <= e_utc,
        )
        if data_source != "ALL":
            rq = rq.filter(TelemetryReading.data_source == data_source)
        readings: List[TelemetryReading] = rq.order_by(TelemetryReading.timestamp_utc).all()

        voltages = [r.voltage_secondary_v for r in readings if r.voltage_secondary_v is not None]
        avg_temps = [r.avg_temp_c for r in readings if r.avg_temp_c is not None]
        max_temps = [r.max_temp_c for r in readings if r.max_temp_c is not None]

        sensor_stats: Dict[str, Dict[str, Optional[float]]] = {}
        for code, attr in [("T1", "t1_c"), ("T2", "t2_c"), ("T3", "t3_c"), ("T4", "t4_c"), ("V1", "voltage_secondary_v")]:
            vals = [getattr(r, attr) for r in readings if getattr(r, attr) is not None]
            sensor_stats[code] = {
                "count": len(vals),
                "min": round(min(vals), 2) if vals else None,
                "max": round(max(vals), 2) if vals else None,
                "avg": round(sum(vals) / len(vals), 2) if vals else None,
            }

        hq = db.query(TransformerHealthHistory).filter(
            TransformerHealthHistory.transformer_id == transformer.id,
            TransformerHealthHistory.timestamp_utc >= s_utc,
            TransformerHealthHistory.timestamp_utc <= e_utc,
        )
        if data_source != "ALL":
            hq = hq.filter(TransformerHealthHistory.data_source == data_source)
        health_rows = hq.order_by(TransformerHealthHistory.timestamp_utc).all()
        health_scores = [h.overall_score for h in health_rows]

        aq = db.query(Alert).filter(
            Alert.transformer_id == transformer.id,
            Alert.last_triggered_at >= s_utc,
            Alert.last_triggered_at <= e_utc,
        )
        if data_source != "ALL":
            aq = aq.filter(Alert.data_source == data_source)
        alerts = aq.order_by(desc(Alert.last_triggered_at)).all()

        pq = db.query(Prediction).filter(
            Prediction.transformer_id == transformer.id,
            Prediction.timestamp_utc >= s_utc,
            Prediction.timestamp_utc <= e_utc,
        )
        if data_source != "ALL":
            pq = pq.filter(Prediction.data_source == data_source)
        predictions = pq.order_by(desc(Prediction.timestamp_utc)).limit(20).all()

        devices = db.query(Device).filter(Device.transformer_id == transformer.id).all()

        anomaly_items: List[str] = []
        recommendations: List[str] = []
        for p in predictions:
            try:
                anomaly_items.extend(json.loads(p.detected_anomalies_json))
            except Exception:
                pass
            if p.recommended_action:
                recommendations.append(p.recommended_action)

        return {
            "project_name": "AI-Based Transformer Health Monitoring & Predictive Maintenance (Edge AI + LoRa)",
            "transformer_code": transformer.transformer_code,
            "transformer_name": transformer.name,
            "transformer_type": transformer.transformer_type,
            "nominal_primary_v": transformer.nominal_primary_voltage,
            "nominal_secondary_v": transformer.nominal_secondary_voltage,
            "period": period,
            "data_source_filter": data_source,
            "start_ist": format_ist(s_utc),
            "end_ist": format_ist(e_utc),
            "generated_at_ist": format_ist(datetime.now(timezone.utc)),
            "total_readings": len(readings),
            "voltage_stats": {
                "min_v": round(min(voltages), 3) if voltages else None,
                "max_v": round(max(voltages), 3) if voltages else None,
                "avg_v": round(sum(voltages) / len(voltages), 3) if voltages else None,
            },
            "temperature_stats": {
                "min_avg_c": round(min(avg_temps), 2) if avg_temps else None,
                "max_c": round(max(max_temps), 2) if max_temps else None,
                "avg_c": round(sum(avg_temps) / len(avg_temps), 2) if avg_temps else None,
            },
            "sensor_performance": sensor_stats,
            "health_trend": {
                "samples": len(health_scores),
                "min_score": round(min(health_scores), 1) if health_scores else None,
                "max_score": round(max(health_scores), 1) if health_scores else None,
                "avg_score": round(sum(health_scores) / len(health_scores), 1) if health_scores else None,
                "latest_score": health_rows[-1].overall_score if health_rows else None,
                "latest_condition": health_rows[-1].condition if health_rows else "NO_DATA",
            },
            "alert_summary": {
                "total": len(alerts),
                "critical": sum(1 for a in alerts if a.severity == "CRITICAL"),
                "warning": sum(1 for a in alerts if a.severity == "WARNING"),
                "active": sum(1 for a in alerts if a.status == "ACTIVE"),
                "recent_alerts": [
                    {
                        "alert_code": a.alert_code,
                        "severity": a.severity,
                        "category": a.category,
                        "title": a.title,
                        "status": a.status,
                        "timestamp_ist": format_ist(a.last_triggered_at),
                    }
                    for a in alerts[:15]
                ],
            },
            "detected_anomalies": list(dict.fromkeys(anomaly_items))[:15],
            "ai_recommendations": list(dict.fromkeys(recommendations))[:10],
            "device_availability": [
                {
                    "device_code": d.device_code,
                    "status": d.status,
                    "packet_count": d.packet_count,
                    "packet_loss_count": d.packet_loss_count,
                    "last_rssi": d.last_rssi,
                    "last_packet_ist": format_ist(d.last_packet_at),
                }
                for d in devices
            ],
            "readings": readings,
        }

    @classmethod
    def generate_csv(cls, report: Dict[str, Any]) -> bytes:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Project", report["project_name"]])
        writer.writerow(["Transformer", f"{report['transformer_code']} - {report['transformer_name']}"])
        writer.writerow(["Voltage Configuration", f"Primary Nominal {report['nominal_primary_v']}V AC / Measured Secondary {report['nominal_secondary_v']}V AC"])
        writer.writerow(["Reporting Period", f"{report['start_ist']} to {report['end_ist']}"])
        writer.writerow(["Data Source Filter", report["data_source_filter"]])
        writer.writerow([])
        writer.writerow([
            "ID",
            "Timestamp (IST)",
            "Timestamp (UTC)",
            "Data Source",
            "Secondary Voltage (V AC)",
            "Derived Primary Eq (V AC)",
            "T1 (°C)",
            "T2 (°C)",
            "T3 (°C)",
            "T4 (°C)",
            "Avg Temp (°C)",
            "Max Temp (°C)",
            "Max Sensor",
            "Protocol",
            "RSSI (dBm)",
            "SNR (dB)",
        ])
        for r in report["readings"]:
            writer.writerow([
                r.id,
                format_ist(r.timestamp_utc),
                r.timestamp_utc.isoformat(),
                r.data_source,
                r.voltage_secondary_v if r.voltage_secondary_v is not None else "No data",
                r.voltage_primary_est_v if r.voltage_primary_est_v is not None else "No data",
                r.t1_c if r.t1_c is not None else "No data",
                r.t2_c if r.t2_c is not None else "No data",
                r.t3_c if r.t3_c is not None else "No data",
                r.t4_c if r.t4_c is not None else "No data",
                r.avg_temp_c if r.avg_temp_c is not None else "No data",
                r.max_temp_c if r.max_temp_c is not None else "No data",
                r.max_temp_sensor or "N/A",
                r.comm_protocol,
                r.rssi if r.rssi is not None else "N/A",
                r.snr if r.snr is not None else "N/A",
            ])
        return output.getvalue().encode("utf-8")

    @classmethod
    def _ascii_safe(cls, text: str) -> str:
        return (
            text.replace("°", " deg ")
            .replace("Δ", "Delta ")
            .replace("σ", "sigma")
            .encode("latin-1", errors="replace")
            .decode("latin-1")
        )

    @classmethod
    def generate_pdf(cls, report: Dict[str, Any]) -> bytes:
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        def line_cell(text: str, h: float = 5, fill: bool = False) -> None:
            pdf.set_x(pdf.l_margin)
            pdf.cell(pdf.epw, h, cls._ascii_safe(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=fill)

        def line_multi(text: str, h: float = 5) -> None:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.epw, h, cls._ascii_safe(text))

        pdf.set_font("Helvetica", "B", 14)
        line_cell("Transformer Health & Predictive Maintenance Report", h=8)
        pdf.set_font("Helvetica", "", 9)
        line_cell(f"Project: {report['project_name']}")
        line_cell(
            f"Transformer: {report['transformer_code']} | {report['transformer_name']} ({report['transformer_type']})"
        )
        line_cell(
            f"Voltage Rating: {report['nominal_primary_v']}V AC Primary -> {report['nominal_secondary_v']}V AC Secondary Sensor"
        )
        line_cell(
            f"Period ({report['period'].upper()}): {report['start_ist']} to {report['end_ist']} | Source: {report['data_source_filter']}"
        )
        line_cell(f"Generated: {report['generated_at_ist']} | Total Stored Readings: {report['total_readings']}")
        pdf.ln(4)

        def section(title: str) -> None:
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_fill_color(230, 238, 248)
            line_cell(title, h=7, fill=True)
            pdf.set_font("Helvetica", "", 9)

        section("1. Voltage & Temperature Summary")
        vs = report["voltage_stats"]
        ts = report["temperature_stats"]
        line_cell(
            f"Secondary Voltage (6V nominal): Min={vs['min_v']} V | Avg={vs['avg_v']} V | Max={vs['max_v']} V",
            h=6,
        )
        line_cell(
            f"Temperature Summary: Min Avg={ts['min_avg_c']} C | Overall Avg={ts['avg_c']} C | Peak={ts['max_c']} C",
            h=6,
        )
        pdf.ln(2)

        section("2. Sensor-Wise Performance")
        for code, st in report["sensor_performance"].items():
            line_cell(
                f"  {code}: samples={st['count']}, min={st['min']}, avg={st['avg']}, max={st['max']}"
            )
        pdf.ln(2)

        section("3. Transformer Health Trend")
        ht = report["health_trend"]
        line_cell(
            f"Samples={ht['samples']} | Latest={ht['latest_score']} ({ht['latest_condition']}) | Min={ht['min_score']} | Avg={ht['avg_score']} | Max={ht['max_score']}",
            h=6,
        )
        pdf.ln(2)

        section("4. Alert Summary & Device Availability")
        als = report["alert_summary"]
        line_cell(
            f"Total Alerts={als['total']} | Active={als['active']} | Critical={als['critical']} | Warning={als['warning']}",
            h=6,
        )
        for d in report["device_availability"]:
            line_cell(
                f"  Device {d['device_code']}: status={d['status']}, packets={d['packet_count']}, rssi={d['last_rssi']} dBm, last={d['last_packet_ist']}"
            )
        pdf.ln(2)

        section("5. Detected Anomalies & AI Recommendations")
        if not report["detected_anomalies"]:
            line_cell("  No anomalies recorded in this period.")
        else:
            for anom in report["detected_anomalies"]:
                line_multi(f"  - {anom}")
        if report["ai_recommendations"]:
            pdf.ln(1)
            for rec in report["ai_recommendations"]:
                line_multi(f"  * {rec}")

        return bytes(pdf.output())
