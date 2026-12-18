from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "cricketverse"}


def test_openapi_exposes_versioned_health_route(client: TestClient):
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]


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
