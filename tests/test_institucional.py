import pytest
from fastapi import HTTPException
from app.core.institucional import validar_filtros

@pytest.mark.parametrize("colegio,ubicacion,esperada", [("CSF", "", "HS"), ("CSF", "HS", "HS"), ("CMV", "PRE", "PRE"), ("CMV", "ELE", "ELE"), ("CMV", "HS", "HS"), ("", "", ""), ("", "ELE", "ELE")])
def test_filtros_validos(colegio, ubicacion, esperada):
    assert validar_filtros(colegio, ubicacion) == esperada

@pytest.mark.parametrize("colegio,ubicacion", [("CSF", "PRE"), ("CSF", "ELE"), ("XXX", "HS"), ("CMV", "XXX")])
def test_filtros_invalidos(colegio, ubicacion):
    with pytest.raises(HTTPException) as error:
        validar_filtros(colegio, ubicacion)
    assert error.value.status_code == 422
