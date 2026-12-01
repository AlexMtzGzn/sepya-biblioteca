
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.database import Base, get_db
from tests.test_plantillas import configuracion


URL = "/api/v1/plantillas"


@pytest.fixture
def cliente():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    Session = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def obtener_db_pruebas():

        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = obtener_db_pruebas

    try:

        with TestClient(app) as client:
            yield client

    finally:

        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def datos_plantilla(**cambios):

    return configuracion(**cambios).model_dump()


def crear_ejemplo(cliente, **cambios):

    respuesta = cliente.post(
        URL,
        json=datos_plantilla(**cambios),
    )

    assert respuesta.status_code == 201, respuesta.text

    return respuesta.json()


def test_api_listar(cliente):

    crear_ejemplo(cliente)

    respuesta = cliente.get(URL)

    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 1


def test_api_crear(cliente):

    plantilla = crear_ejemplo(cliente)

    assert plantilla["id"] > 0
    assert plantilla["nombre"] == "Dewey de prueba"
    assert plantilla["ancho"] == 25


def test_api_consultar(cliente):

    plantilla = crear_ejemplo(cliente)

    respuesta = cliente.get(
        f"{URL}/{plantilla['id']}"
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == plantilla["id"]


def test_api_actualizar(cliente):

    plantilla = crear_ejemplo(cliente)

    respuesta = cliente.put(
        f"{URL}/{plantilla['id']}",
        json=datos_plantilla(
            nombre="Dewey actualizado",
            fuente_principal=15,
        ),
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["nombre"] == "Dewey actualizado"
    assert respuesta.json()["fuente_principal"] == 15


def test_api_duplicar(cliente):

    plantilla = crear_ejemplo(
        cliente,
        predeterminada=True,
    )

    respuesta = cliente.post(
        f"{URL}/{plantilla['id']}/duplicar",
        json={"nombre": "Copia Dewey"},
    )

    assert respuesta.status_code == 201

    copia = respuesta.json()

    assert copia["id"] != plantilla["id"]
    assert copia["nombre"] == "Copia Dewey"
    assert copia["predeterminada"] is False
    assert copia["activa"] is True


def test_api_desactivar(cliente):

    plantilla = crear_ejemplo(cliente)

    respuesta = cliente.post(
        f"{URL}/{plantilla['id']}/desactivar"
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["activa"] is False


def test_api_predeterminada(cliente):

    primera = crear_ejemplo(
        cliente,
        nombre="Primera",
        predeterminada=True,
    )

    segunda = crear_ejemplo(
        cliente,
        nombre="Segunda",
    )

    respuesta = cliente.post(
        f"{URL}/{segunda['id']}/predeterminada"
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["predeterminada"] is True

    anterior = cliente.get(
        f"{URL}/{primera['id']}"
    )

    assert anterior.json()["predeterminada"] is False


def test_api_no_encontrada(cliente):

    respuesta = cliente.get(f"{URL}/9999")

    assert respuesta.status_code == 404


def test_api_nombre_duplicado(cliente):

    crear_ejemplo(cliente)

    respuesta = cliente.post(
        URL,
        json=datos_plantilla(),
    )

    assert respuesta.status_code == 422


def test_api_distribucion_invalida(cliente):

    datos = datos_plantilla()
    datos["columnas"] = 20

    respuesta = cliente.post(
        URL,
        json=datos,
    )

    assert respuesta.status_code == 422


def test_api_proteger_predeterminada(cliente):

    plantilla = crear_ejemplo(
        cliente,
        predeterminada=True,
    )

    respuesta = cliente.post(
        f"{URL}/{plantilla['id']}/desactivar"
    )

    assert respuesta.status_code == 422


def test_api_predeterminada_inactiva(cliente):

    plantilla = crear_ejemplo(
        cliente,
        activa=False,
    )

    respuesta = cliente.post(
        f"{URL}/{plantilla['id']}/predeterminada"
    )

    assert respuesta.status_code == 422
def test_reactivar_plantilla(cliente):
    plantilla = crear_ejemplo(cliente)
    identificador = plantilla["id"]

    respuesta = cliente.post(
        f"/api/v1/plantillas/{identificador}/desactivar"
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["activa"] is False

    respuesta = cliente.post(
        f"/api/v1/plantillas/{identificador}/activar"
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["activa"] is True


def test_eliminar_plantilla(cliente):
    plantilla = crear_ejemplo(cliente)
    identificador = plantilla["id"]

    respuesta = cliente.delete(
        f"/api/v1/plantillas/{identificador}"
    )

    assert respuesta.status_code == 204

    respuesta = cliente.get(
        f"/api/v1/plantillas/{identificador}"
    )

    assert respuesta.status_code == 404


def test_no_eliminar_predeterminada(cliente):
    plantilla = crear_ejemplo(
        cliente,
        predeterminada=True,
    )

    identificador = plantilla["id"]

    respuesta = cliente.delete(
        f"/api/v1/plantillas/{identificador}"
    )

    assert respuesta.status_code == 422


def test_eliminar_inexistente(cliente):
    respuesta = cliente.delete(
        "/api/v1/plantillas/999999"
    )

    assert respuesta.status_code == 404


def test_activar_inexistente(cliente):
    respuesta = cliente.post(
        "/api/v1/plantillas/999999/activar"
    )

    assert respuesta.status_code == 404