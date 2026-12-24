from sqlalchemy import text
from fastapi.testclient import TestClient

from backend.core.config import CURRENT_SCHEMA_REVISION


def test_health_endpoint(client: TestClient):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "cricketverse"}


def test_openapi_exposes_versioned_health_route(client: TestClient):
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]
    assert "/api/v1/health/ready" in response.json()["paths"]


def test_readiness_requires_database_and_current_schema(client: TestClient, db_session):
    unavailable = client.get("/api/v1/health/ready")
    assert unavailable.status_code == 503

    db_session.execute(
        text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
    )
    db_session.execute(
        text("INSERT INTO alembic_version (version_num) VALUES (:revision)"),
        {"revision": CURRENT_SCHEMA_REVISION},
    )
    db_session.commit()

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.json()["schema_revision"] == CURRENT_SCHEMA_REVISION


def test_create_and_list_cricket_format(client: TestClient):
    create_response = client.post(
        "/api/v1/cricket/formats",
        json={"code": "T20", "name": "Twenty20", "description": "Limited-overs cricket format"},
    )

    assert create_response.status_code == 201
    created = create_response.json()
    assert created["code"] == "T20"
    assert created["name"] == "Twenty20"

    list_response = client.get("/api/v1/cricket/formats")

    assert list_response.status_code == 200
    assert list_response.json() == [created]
