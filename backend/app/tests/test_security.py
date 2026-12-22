from datetime import datetime, timezone

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter


def test_unauthorized_access_and_invalid_credentials(client):
    assert client.get("/api/v1/telemetry/latest").status_code == 401
    assert client.get("/api/v1/alerts").status_code == 401
    assert client.post("/api/v1/telemetry", json={}).status_code == 401

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401


def test_rbac_permission_violations(client, viewer_headers, engineer_headers):
    # Viewer cannot start simulation, acknowledge alerts, update config, or register devices
    assert (
        client.post(
            "/api/v1/simulation/start",
            headers=viewer_headers,
            json={"scenario": "normal", "speed": 1.0},
        ).status_code
        == 403
    )
    assert client.post("/api/v1/alerts/1/acknowledge", headers=viewer_headers).status_code == 403
    assert (
        client.put(
            "/api/v1/transformer/config",
            headers=viewer_headers,
            json={"temp_warning_c": 60.0},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/users", headers=viewer_headers).status_code == 403

    # Engineer cannot modify admin-only transformer config or list users
    assert (
        client.put(
            "/api/v1/transformer/config",
            headers=engineer_headers,
            json={"temp_warning_c": 60.0},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/users", headers=engineer_headers).status_code == 403


def test_sql_injection_xss_and_malformed_payload_protection(client, admin_headers):
    # SQL injection attempt in login
    sqli_login = client.post(
        "/api/v1/auth/login",
        json={"username": "admin' OR '1'='1", "password": "wrongpass"},
    )
    assert sqli_login.status_code == 401

    # SQL injection attempt in query param
    sqli_query = client.get(
        "/api/v1/telemetry/latest?transformer_code=TR-001' OR 1=1--",
        headers=admin_headers,
    )
    assert sqli_query.status_code == 404

    # XSS payload in device registration rejected by strict pattern validator
    xss_dev = client.post(
        "/api/v1/devices",
        headers=admin_headers,
        json={
            "device_code": "<script>alert(1)</script>",
            "transformer_code": "TR-001",
            "device_type": "ESP32",
            "name": "Bad",
        },
    )
    assert xss_dev.status_code == 422

    # Malformed telemetry payload rejected
    settings = get_settings()
    bad_telemetry = client.post(
        "/api/v1/telemetry",
        headers={"X-Device-Key": settings.DEVICE_INGESTION_API_KEY},
        json={
            "transformer_id": "TR-001",
            "device_id": "ESP32-001",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "voltage": -999,
            "temperatures": {"T1": 35.0},
        },
    )
    assert bad_telemetry.status_code == 422


def test_rate_limit_enforcement_on_auth_endpoint(client):
    rate_limiter.reset()
    settings = get_settings()
    hit_429 = False
    for _ in range(settings.AUTH_RATE_LIMIT_PER_MINUTE + 3):
        resp = client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "wrongpass"},
        )
        if resp.status_code == 429:
            hit_429 = True
            assert "Retry-After" in resp.headers
            break
    assert hit_429 is True
