from fastapi.testclient import TestClient
from app.main import app
from app.api import catalogo

class KohaFalso:
    def get(self, endpoint, params=None):
        return [{"biblio_id": 1, "title": "Libro de prueba"}]
    def buscar_ejemplares(self, filtros, pagina, limite):
        assert filtros.get("location") == "HS"
        return [{"external_id": "1", "location": "HS"}]
    def close(self): pass

def test_catalogo(monkeypatch):
    monkeypatch.setattr(catalogo, "KohaClient", KohaFalso)
    with TestClient(app) as c:
        assert c.get("/biblioteca/catalogo").status_code == 200
        r = c.get("/api/v1/catalogo?colegio=CSF&ubicacion=ELE")
        assert r.status_code == 422
        r = c.get("/api/v1/catalogo?colegio=CSF&ubicacion=HS")
        assert r.status_code == 200
        assert r.json()["resultados"][0]["biblio_id"] == 1
        assert c.get("/api/v1/catalogo/1/ejemplares?colegio=CSF").status_code == 200
