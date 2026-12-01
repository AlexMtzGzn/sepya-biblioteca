import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.db.database import Base
from app.models.inventario import Inventario, InventarioEjemplar, InventarioEscaneo

@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()

@pytest.mark.parametrize("colegio,ubicacion", [("CMV","PRE"),("CMV","ELE"),("CMV","HS"),("CSF","HS")])
def test_inventario_valido(db, colegio, ubicacion):
    inv = Inventario(nombre="Prueba", colegio=colegio, ubicacion=ubicacion)
    db.add(inv)
    db.commit()
    assert inv.estado == "en_proceso"

@pytest.mark.parametrize("colegio,ubicacion", [("CSF","PRE"),("CSF","ELE"),("XXX","HS")])
def test_inventario_invalido(db, colegio, ubicacion):
    db.add(Inventario(nombre="Prueba", colegio=colegio, ubicacion=ubicacion))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()

def test_escaneos_repetidos(db):
    inv = Inventario(nombre="Prueba", colegio="CMV", ubicacion="HS")
    db.add(inv)
    db.flush()
    for resultado in ("encontrado", "duplicado"):
        db.add(InventarioEscaneo(inventario_id=inv.id, codigo_barras="001", resultado=resultado))
    db.commit()
    assert db.query(InventarioEscaneo).count() == 2

def test_ejemplar_unico(db):
    inv = Inventario(nombre="Prueba", colegio="CMV", ubicacion="HS")
    db.add(inv)
    db.flush()
    for _ in range(2):
        db.add(InventarioEjemplar(inventario_id=inv.id, koha_item_id=1, biblio_id=1, colegio="CMV", ubicacion="HS"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
