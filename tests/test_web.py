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


def test_ejemplares_page():
    response = client.get("/biblioteca/ejemplares")

    assert response.status_code == 200
    assert "Consulta de ejemplares" in response.text


def test_ejemplar_encontrado(monkeypatch):

    from app.web.routes import KohaClient

    def fake_book(self, barcode):
        return {
            "item": {
                "external_id": barcode,
                "collection_code": "CMV",
                "location": "HS",
                "callnumber": "516 EMB",
                "copy_number": "1",
                "holding_library_id": "SEPYA",
            },
            "biblio": {
                "title": "The wing on a flea",
                "author": "Ed Emberley",
                "isbn": "9780316234870",
            },
        }

    monkeypatch.setattr(
        KohaClient,
        "get_book_by_barcode",
        fake_book,
    )

    response = client.get(
        "/biblioteca/ejemplares",
        params={"barcode": "1"},
    )

    assert response.status_code == 200
    assert "The wing on a flea" in response.text
    assert "Colegio Monteverde" in response.text
    assert "516 EMB" in response.text


def test_ejemplar_no_encontrado(monkeypatch):

    from app.web.routes import KohaClient

    monkeypatch.setattr(
        KohaClient,
        "get_book_by_barcode",
        lambda self, barcode: None,
    )

    response = client.get(
        "/biblioteca/ejemplares",
        params={"barcode": "999999"},
    )

    assert response.status_code == 200
    assert "No se encontro el ejemplar" in response.text
