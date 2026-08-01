from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def login() -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "support@noclab.local", "password": "training123"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_liveness_and_request_id() -> None:
    response = client.get("/health/live", headers={"X-Request-ID": "test-request-id"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "test-request-id"


def test_authentication_and_me() -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_REQUIRED"
    response = client.get("/api/v1/auth/me", headers=login())
    assert response.status_code == 200
    assert response.json()["email"] == "support@noclab.local"


def test_not_found_and_validation_are_structured() -> None:
    headers = login()
    missing = client.get("/api/v1/deliveries/999999", headers=headers)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "DELIVERY_NOT_FOUND"
    invalid = client.post("/api/v1/deliveries/1/complete", headers=headers, json={})
    assert invalid.status_code in (409, 422)
    assert "error" in invalid.json()


def test_metrics_are_exposed() -> None:
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text


def test_scenario_activation_round_trip() -> None:
    headers = {"X-Lab-Admin-Key": "local-lab-admin-key"}
    active = client.post(
        "/api/v1/lab/scenarios/retry_storm_rate_limit/activate", headers=headers
    )
    assert active.status_code == 200
    inactive = client.post(
        "/api/v1/lab/scenarios/retry_storm_rate_limit/deactivate", headers=headers
    )
    assert inactive.status_code == 200
