from fastapi.testclient import TestClient

from main import app


def test_health_needs_no_token():
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "file-import-service"}


def test_no_api_description_is_served_without_a_token():
    client = TestClient(app)

    answers = [client.get(path).status_code for path in ("/docs", "/redoc", "/openapi.json")]

    assert answers == [404, 404, 404]
