from app.services.dewey_metadatos import isbn13, metadatos
from app.services.dewey_interno import ampliar

def test_isbn_equivalente():
    assert isbn13("0156013924")=="9780156013925"
    assert isbn13("9780156013926") is None

def test_coincidencia_local():
    class K:
        def get(self,*a,**kw): return []
    marc={"fields":[{"020":{"subfields":[{"a":"0156013924"}]}},{"100":{"subfields":[{"a":"Saint-Exupery, Antoine"}]}},{"082":{"subfields":[{"a":"843/.912"}]}}]}
    r=ampliar(K(),2,marc,"843.912 SAI")
    assert r["estado"]=="clasificacion_correcta"
    assert r["metadatos"]["isbn13"]==["9780156013925"]
