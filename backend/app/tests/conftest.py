import os
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Force test-safe settings before importing app modules
os.environ["DATABASE_URL"] = "sqlite:///./test_suite.db"
os.environ["MQTT_ENABLED"] = "false"

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.core.rate_limit import rate_limiter  # noqa: E402
from app.main import app  # noqa: E402
from app.services.seed_service import seed_initial_data  # noqa: E402
from app.simulation.engine import simulation_engine  # noqa: E402

TEST_ENGINE = create_engine(
    "sqlite:///./test_suite.db",
    connect_args={"check_same_thread": False},
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


@pytest.fixture(scope="function")
def db_session(monkeypatch) -> Generator[Session, None, None]:
    monkeypatch.setattr("app.simulation.engine.SessionLocal", TestSessionLocal)
    monkeypatch.setattr("app.core.database.SessionLocal", TestSessionLocal)
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    db = TestSessionLocal()
    simulation_engine.stop(db=db)
    rate_limiter.reset()
    seed_initial_data(db)
    try:
        yield db
    finally:
        simulation_engine.stop(db=db)
        db.close()


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def get_auth_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client: TestClient) -> dict[str, str]:
    s = get_settings()
    return get_auth_headers(client, s.DEFAULT_ADMIN_USERNAME, s.DEFAULT_ADMIN_PASSWORD)


@pytest.fixture
def engineer_headers(client: TestClient) -> dict[str, str]:
    s = get_settings()
    return get_auth_headers(client, s.DEFAULT_ENGINEER_USERNAME, s.DEFAULT_ENGINEER_PASSWORD)


@pytest.fixture
def viewer_headers(client: TestClient) -> dict[str, str]:
    s = get_settings()
    return get_auth_headers(client, s.DEFAULT_VIEWER_USERNAME, s.DEFAULT_VIEWER_PASSWORD)
