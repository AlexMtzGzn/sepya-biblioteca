from app.services.dewey_service import normalizar_dewey, recomendar


def test_normalizar():
    assert normalizar_dewey("843/.912") == "843.912"
    assert normalizar_dewey("005.1") == "005.1"
    assert normalizar_dewey("843 texto") is None


def test_recomendacion():
    marc = {"fields": [{"100": {"subfields": [{"a": "Saint-Exupery, Antoine"}]}}, {"082": {"subfields": [{"a": "843/.912"}, {"2": "21"}]}}]}
    r = recomendar(marc)
    assert r["opciones"][0]["signatura_propuesta"] == "843.912 SAI"
    assert r["opciones"][0]["evidencias"][0]["edicion"] == "21"


def test_conflicto_y_ausencia():
    assert recomendar({"fields": []})["estado"] == "sin_evidencia"
    r = recomendar({"fields": [{"082": {"subfields": [{"a": "843"}, {"a": "840"}]}}]})
    assert r["estado"] == "conflicto"
    assert len(r["opciones"]) == 2
