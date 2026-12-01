from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["sistema"] == "SEPYA Biblioteca"
    assert response.json()["estado"] == "activo"


def test_health():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/ejemplares/{barcode}" in response.json()["paths"]
