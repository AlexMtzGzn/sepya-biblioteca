import json
import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.database import Base, get_db
from app.api import inventarios

URL = '/api/v1/inventarios'

def item(n, colegio='CMV', ubicacion='HS', prestado=False, retirado=False):
    return dict(item_id=n, biblio_id=n, external_id=str(n), collection_code=colegio,
                location=ubicacion, callnumber='516 EMB', withdrawn=int(retirado),
                checked_out_date='2026-12-10' if prestado else None)

@pytest.fixture
def entorno(tmp_path, monkeypatch):
    engine = create_engine('sqlite:///' + str(tmp_path / 'pruebas.db'), connect_args={'check_same_thread': False})
    @event.listens_for(engine, 'connect')
    def configurar(conn, record):
        conn.execute('PRAGMA foreign_keys=ON')
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    def db():
        with Session() as session:
            yield session
    class KohaFalso:
        items = [item(1), item(2, prestado=True), item(3), item(4, 'CSF'), item(5, retirado=True)]
        falla = False
        def get(self, endpoint, params=None):
            if self.falla: raise httpx.ConnectError('Koha simulado no disponible')
            if endpoint == 'biblios':
                ids = json.loads(params['q'])['biblio_id']['-in']
                assert len(ids) <= 50
                return [dict(biblio_id=n,title=f'Libro {n}',subtitle='Subtítulo',author='Autor',isbn='00123') for n in ids]
            assert endpoint == 'items'
            filtros = json.loads(params['q'])
            datos = [i for i in self.items if all(i[k] in v['-in'] if isinstance(v,dict) else i[k] == v for k,v in filtros.items())]
            inicio = (params['_page']-1)*params['_per_page']
            return datos[inicio:inicio+params['_per_page']]
        def get_item_by_barcode(self, codigo):
            if self.falla: raise httpx.ConnectError('Koha simulado no disponible')
            return next((i for i in self.items if i['external_id']==codigo), None)
        def close(self): pass
    monkeypatch.setattr(inventarios, 'KohaClient', KohaFalso)
    anterior = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = db
    try:
        with TestClient(app) as cliente:
            yield cliente, KohaFalso
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(anterior)
        engine.dispose()

@pytest.fixture
def cliente(entorno): return entorno[0]

def crear(c, **kwargs):
    datos = dict(nombre='Inventario de prueba', colegio='CMV', ubicacion='HS')
    datos.update(kwargs)
    r = c.post(URL, json=datos)
    assert r.status_code == 201, r.text
    return r.json()

def leer(c, id, codigo): return c.post(f'{URL}/{id}/escanear', json={'codigo_barras':codigo})

def test_creacion(cliente):
    i = crear(cliente)
    assert (i['esperados'],i['encontrados'],i['prestados_no_localizados'],i['pendientes'],i['avance']) == (3,0,1,2,0)
    assert cliente.get(URL).json()[0]['id']==i['id']
    assert len(cliente.get(f"{URL}/{i['id']}/ejemplares").json())==3

@pytest.mark.parametrize('datos',[{'colegio':'CSF','ubicacion':'PRE'},{'colegio':'CSF','ubicacion':'ELE'},{'colegio':'XXX'},{'nombre':'   '}])
def test_validacion(cliente,datos):
    cuerpo=dict(nombre='Prueba',colegio='CMV',ubicacion='HS'); cuerpo.update(datos)
    assert cliente.post(URL,json=cuerpo).status_code==422

def test_abierto_duplicado(cliente):
    i=crear(cliente)
    cuerpo=dict(nombre='Otro',colegio='CMV',ubicacion='HS')
    assert cliente.post(URL,json=cuerpo).status_code==409
    assert cliente.post(f"{URL}/{i['id']}/pausar").status_code==200
    assert cliente.post(URL,json=cuerpo).status_code==409
    assert crear(cliente,colegio='CSF')['esperados']==1

@pytest.mark.parametrize('codigo,resultado',[('1','encontrado'),('2','prestado'),('4','mal_ubicado'),('999','desconocido')])
def test_lecturas(cliente,codigo,resultado):
    i=crear(cliente)['id']; r=leer(cliente,i,codigo)
    assert r.status_code==200,r.text
    assert r.json()['lectura']['resultado']==resultado
    assert r.json()['inventario']['encontrados']==int(resultado in ('encontrado','prestado'))

def test_duplicado_historial(cliente):
    i=crear(cliente)['id']; leer(cliente,i,'1'); r=leer(cliente,i,'1').json()
    assert r['lectura']['resultado']=='duplicado'
    assert r['inventario']['encontrados']==1
    assert r['inventario']['avance']==33.33
    assert [x['resultado'] for x in cliente.get(f'{URL}/{i}/escaneos').json()]==['duplicado','encontrado']

def test_pausa_reanudacion(cliente):
    i=crear(cliente)['id']; leer(cliente,i,'1')
    assert cliente.post(f'{URL}/{i}/pausar').json()['estado']=='pausado'
    assert leer(cliente,i,'3').status_code==409
    assert cliente.post(f'{URL}/{i}/reanudar').json()['encontrados']==1
    assert leer(cliente,i,'3').json()['inventario']['encontrados']==2

@pytest.mark.parametrize('accion,estado',[('finalizar','finalizado'),('cancelar','cancelado')])
def test_cierre(cliente,accion,estado):
    i=crear(cliente)['id']; r=cliente.post(f'{URL}/{i}/{accion}')
    assert r.status_code==200
    assert r.json()['estado']==estado and r.json()['fecha_cierre']
    assert leer(cliente,i,'1').status_code==409
    assert cliente.post(f'{URL}/{i}/reanudar').status_code==409
    assert cliente.get(f'{URL}/{i}/escaneos').json()==[]
    assert crear(cliente)['id']!=i

def test_koha_caido(entorno):
    c,k=entorno; i=crear(c)['id']; k.falla=True
    assert leer(c,i,'1').status_code==502
    assert c.get(f'{URL}/{i}/escaneos').json()==[]
    assert c.post(URL,json=dict(nombre='Otro',colegio='CSF',ubicacion='HS')).status_code==502
    assert len(c.get(URL).json())==1

def test_inexistente(cliente):
    assert cliente.get(f'{URL}/999').status_code==404
    assert leer(cliente,999,'1').status_code==404

def test_paginacion(entorno):
    c,k=entorno; k.items=[item(n) for n in range(1,106)]
    i=crear(c); assert i['esperados']==105
    assert len(c.get(f"{URL}/{i['id']}/ejemplares?limite=50&desplazamiento=100").json())==5

def test_codigo_vacio(cliente):
    i=crear(cliente)['id']; assert leer(cliente,i,'   ').status_code==422
    assert cliente.get(f'{URL}/{i}/escaneos').json()==[]

def test_inventario_vacio(cliente):
    i=crear(cliente,ubicacion='PRE'); assert i['esperados']==0 and i['avance']==0

def test_web(cliente):
    i=crear(cliente)['id']
    assert cliente.get('/biblioteca/inventarios').status_code==200
    assert cliente.get(f'/biblioteca/inventarios/{i}').status_code==200


def test_fotografia_bibliografica(cliente):
    i=crear(cliente)['id']
    e=cliente.get(f'{URL}/{i}/ejemplares').json()[0]
    assert (e['titulo'],e['subtitulo'],e['autor'],e['isbn']) == ('Libro 1','Subtítulo','Autor','00123')
    assert cliente.get(f'{URL}/{i}').json()['fecha_inicio'].endswith(('Z','+00:00'))
    leer(cliente,i,'1')
    assert cliente.get(f'{URL}/{i}/escaneos').json()[0]['fecha'].endswith(('Z','+00:00'))


def test_bibliografia_incompleta(entorno,monkeypatch):
    c,k=entorno
    original=k.get
    def incompleta(self,endpoint,params=None):
        return [] if endpoint=='biblios' else original(self,endpoint,params)
    monkeypatch.setattr(k,'get',incompleta)
    assert c.post(URL,json=dict(nombre='Prueba',colegio='CMV',ubicacion='HS')).status_code==502
    assert c.get(URL).json()==[]


def test_prestamos_actualizados(entorno):
    c,k=entorno; i=crear(c)['id']
    leer(c,i,'1')
    k.items=[item(1),item(2),item(3,prestado=True)]
    r=c.post(f'{URL}/{i}/finalizar')
    assert r.status_code==200,r.text
    assert r.json()['fecha_verificacion_prestamos']
    assert (r.json()['encontrados'],r.json()['pendientes'],r.json()['prestados_no_localizados'])==(1,1,1)
    e=c.get(f'{URL}/{i}/ejemplares').json()
    assert [(x['prestado_inicial'],x['prestado_al_cierre'],x['prestado']) for x in e]==[(False,False,False),(True,False,False),(False,True,True)]
    k.items=[item(1),item(2),item(3)]
    assert c.get(f'{URL}/{i}').json()['prestados_no_localizados']==1

@pytest.mark.parametrize('falla',['conexion','incompleto'])
def test_cierre_fallido(entorno,falla):
    c,k=entorno; i=crear(c)['id']
    if falla=='conexion': k.falla=True
    else: k.items=[item(1)]
    assert c.post(f'{URL}/{i}/finalizar').status_code==502
    assert c.get(f'{URL}/{i}').json()['estado']=='en_proceso'
    assert all(e['prestado_al_cierre'] is None for e in c.get(f'{URL}/{i}/ejemplares').json())

def test_cancelar_sin_koha(entorno):
    c,k=entorno; i=crear(c)['id']; k.falla=True
    assert c.post(f'{URL}/{i}/cancelar').status_code==200
    assert c.get(f'{URL}/{i}').json()['fecha_verificacion_prestamos'] is None

def test_cierre_lotes(entorno):
    c,k=entorno; k.items=[item(n) for n in range(1,106)]
    i=crear(c)['id']; assert c.post(f'{URL}/{i}/pausar').status_code==200
    assert c.post(f'{URL}/{i}/finalizar').status_code==200
    assert all(e['prestado_al_cierre'] is False for e in c.get(f'{URL}/{i}/ejemplares?limite=500').json())
