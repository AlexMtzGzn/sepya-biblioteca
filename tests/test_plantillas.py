
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.schemas.plantilla import ConfiguracionPlantilla

from app.repositories.plantillas import (
    listar_plantillas,
    obtener_plantilla,
    obtener_predeterminada,
    crear_plantilla,
    actualizar_plantilla,
    duplicar_plantilla,
    desactivar_plantilla,
    establecer_predeterminada,
)


@pytest.fixture
def db():

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    Session = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    with Session() as session:
        yield session

    engine.dispose()


def configuracion(**cambios):

    datos = {
        "nombre": "Dewey de prueba",
        "tipo": "dewey",
        "papel": "carta",
        "ancho": 25,
        "alto": 35,
        "columnas": 7,
        "filas": 6,
        "margen_superior": 27.2,
        "margen_izquierdo": 14.45,
        "separacion_x": 2,
        "separacion_y": 3,
        "tamano_logo": 10,
        "fuente_principal": 14,
        "fuente_secundaria": 11,
        "altura_barcode": 10,
        "ancho_barra": 0.33,
        "mostrar_logo": True,
        "mostrar_colegio": True,
        "mostrar_ubicacion": True,
        "mostrar_guias": True,
        "predeterminada": False,
        "activa": True,
    }

    datos.update(cambios)

    return ConfiguracionPlantilla.model_validate(datos)


def test_crear_plantilla(db):

    p = crear_plantilla(db, configuracion())

    assert p.id is not None
    assert p.nombre == "Dewey de prueba"
    assert p.ancho == 25
    assert p.activa is True


def test_listar_plantillas(db):

    crear_plantilla(
        db,
        configuracion(nombre="Plantilla A"),
    )

    crear_plantilla(
        db,
        configuracion(nombre="Plantilla B"),
    )

    assert len(listar_plantillas(db)) == 2


def test_obtener_plantilla(db):

    p = crear_plantilla(db, configuracion())

    resultado = obtener_plantilla(db, p.id)

    assert resultado.id == p.id
    assert resultado.nombre == p.nombre


def test_actualizar_plantilla(db):

    p = crear_plantilla(db, configuracion())

    resultado = actualizar_plantilla(
        db,
        p.id,
        configuracion(
            nombre="Dewey actualizado",
            fuente_principal=15,
        ),
    )

    assert resultado.nombre == "Dewey actualizado"
    assert resultado.fuente_principal == 15


def test_duplicar_plantilla(db):

    original = crear_plantilla(
        db,
        configuracion(predeterminada=True),
    )

    copia = duplicar_plantilla(
        db,
        original.id,
        "Copia Dewey",
    )

    assert copia.id != original.id
    assert copia.nombre == "Copia Dewey"
    assert copia.ancho == original.ancho
    assert copia.alto == original.alto
    assert copia.predeterminada is False
    assert copia.activa is True


def test_nombre_duplicado(db):

    crear_plantilla(db, configuracion())

    with pytest.raises(ValueError):
        crear_plantilla(db, configuracion())

    assert len(listar_plantillas(db)) == 1


def test_desactivar_plantilla(db):

    p = crear_plantilla(db, configuracion())

    resultado = desactivar_plantilla(db, p.id)

    assert resultado.activa is False


def test_cambiar_predeterminada(db):

    primera = crear_plantilla(
        db,
        configuracion(
            nombre="Primera",
            predeterminada=True,
        ),
    )

    segunda = crear_plantilla(
        db,
        configuracion(nombre="Segunda"),
    )

    establecer_predeterminada(db, segunda.id)

    db.refresh(primera)
    db.refresh(segunda)

    assert primera.predeterminada is False
    assert segunda.predeterminada is True

    resultado = obtener_predeterminada(db, "dewey")

    assert resultado.id == segunda.id


def test_proteger_predeterminada(db):

    p = crear_plantilla(
        db,
        configuracion(predeterminada=True),
    )

    with pytest.raises(ValueError):
        desactivar_plantilla(db, p.id)

    assert p.activa is True


def test_inactiva_no_puede_ser_predeterminada(db):

    p = crear_plantilla(
        db,
        configuracion(activa=False),
    )

    with pytest.raises(ValueError):
        establecer_predeterminada(db, p.id)

    assert p.predeterminada is False


def test_distribucion_invalida():

    with pytest.raises(ValueError):
        configuracion(columnas=20)


def test_rollo_invalido():

    with pytest.raises(ValueError):
        configuracion(papel="rollo")


def test_rollo_valido():

    p = configuracion(
        papel="rollo",
        columnas=1,
        filas=1,
        margen_superior=0,
        margen_izquierdo=0,
    )

    assert p.capacidad == 1
    assert p.dimensiones_papel == (25, 35)
