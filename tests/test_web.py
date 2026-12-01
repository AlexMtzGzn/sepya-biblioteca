from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_dashboard():
    response = client.get("/biblioteca")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Panel principal" in response.text
    assert "Colegio Monteverde" in response.text
    assert "Colegio Santa Fe" in response.text


def test_static_css():
    response = client.get("/static/css/app.css")

    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]
    assert "--primary" in response.text
