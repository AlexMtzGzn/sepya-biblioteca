from datetime import datetime, timezone
from typing import Literal
import json
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.inventario import Inventario, InventarioEjemplar as Ejemplar, InventarioEscaneo as Escaneo
from app.core.institucional import validar_filtros
from app.services.koha_client import KohaClient

router = APIRouter(prefix='/inventarios', tags=['Inventarios'])

class Crear(BaseModel):
    nombre: str = Field(min_length=1, max_length=150)
    colegio: Literal['CMV','CSF']
    ubicacion: Literal['PRE','ELE','HS']

class Lectura(BaseModel):
    codigo_barras: str = Field(min_length=1, max_length=128)

def datos(obj):
    resultado = {}
    for c in obj.__table__.columns:
        valor = getattr(obj, c.name)
        if isinstance(valor, datetime):
            valor = valor.replace(tzinfo=timezone.utc) if valor.tzinfo is None else valor.astimezone(timezone.utc)
        resultado[c.name] = valor
    return resultado

def obtener(db, id):
    obj = db.get(Inventario,id)
    if obj is None:
        raise HTTPException(404,'Inventario inexistente')
    return obj

def bloquear(db):
    db.rollback()
    db.execute(text('BEGIN IMMEDIATE'))

def resumen(db, inv):
    base = select(func.count()).select_from(Ejemplar).where(Ejemplar.inventario_id==inv.id)
    total = db.scalar(base)
    encontrados = db.scalar(base.where(Ejemplar.encontrado_en.is_not(None)))
    prestados = db.scalar(base.where(Ejemplar.encontrado_en.is_(None), func.coalesce(Ejemplar.prestado_al_cierre, Ejemplar.prestado).is_(True)))
    return {**datos(inv),'esperados':total,'encontrados':encontrados,'prestados_no_localizados':prestados,'pendientes':total-encontrados-prestados,'avance':round(100*encontrados/total,2) if total else 0}

def enriquecer(k, items):
    ids = sorted({i['biblio_id'] for i in items})
    libros = {}
    for inicio in range(0, len(ids), 50):
        grupo = ids[inicio:inicio+50]
        lote = k.get('biblios', params={'q': json.dumps({'biblio_id': {'-in': grupo}}), '_page': 1, '_per_page': 50})
        if not isinstance(lote, list):
            raise ValueError('Respuesta bibliográfica inválida')
        for libro in lote:
            ident = libro['biblio_id']
            if ident not in grupo or ident in libros:
                raise ValueError('Respuesta bibliográfica inconsistente')
            libros[ident] = libro
        if not all(ident in libros for ident in grupo):
            raise ValueError('Información bibliográfica incompleta')
    for i in items:
        libro = libros[i['biblio_id']]
        i['_bibliografia'] = {destino: libro.get(origen) for destino, origen in [('titulo','title'),('subtitulo','subtitle'),('autor','author'),('isbn','isbn')]}
        if any(v is not None and not isinstance(v,str) for v in i['_bibliografia'].values()):
            raise ValueError('Campo bibliográfico inválido')


def recuperar(colegio, ubicacion):
    k = KohaClient()
    items = []
    vistos = set()
    try:
        for pagina in range(1,10001):
            lote = k.get('items',params={'q':json.dumps({'collection_code':colegio,'location':ubicacion}), '_page':pagina,'_per_page':50,'_order_by':'item_id'})
            if not isinstance(lote,list):
                raise ValueError('Respuesta inesperada')
            if not lote:
                enriquecer(k, items)
                return items
            for item in lote:
                ident = item['item_id']
                if ident in vistos or item['collection_code']!=colegio or item['location']!=ubicacion:
                    raise ValueError('Paginacion o filtros inconsistentes')
                vistos.add(ident)
                if not item['withdrawn']:
                    items.append(item)
        raise ValueError('Limite de paginacion alcanzado')
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(502,'No se pudo obtener el inventario completo de Koha')
    finally:
        k.close()

@router.post('',status_code=201)
def crear(s: Crear, db: Session=Depends(get_db)):
    validar_filtros(s.colegio,s.ubicacion)
    if not s.nombre.strip():
        raise HTTPException(422,'Nombre requerido')
    items = recuperar(s.colegio,s.ubicacion)
    bloquear(db)
    if db.scalar(select(Inventario.id).where(Inventario.colegio==s.colegio,Inventario.ubicacion==s.ubicacion,Inventario.estado.in_(['en_proceso','pausado']))) is not None:
        raise HTTPException(409,'Ya existe un inventario abierto para esta ubicacion')
    inv = Inventario(nombre=s.nombre.strip(),colegio=s.colegio,ubicacion=s.ubicacion)
    db.add(inv)
    db.flush()
    for i in items:
        db.add(Ejemplar(inventario_id=inv.id,koha_item_id=i['item_id'],biblio_id=i['biblio_id'],codigo_barras=i.get('external_id'),colegio=s.colegio,ubicacion=s.ubicacion,signatura=i.get('callnumber'),prestado=bool(i['checked_out_date']), **i['_bibliografia']))
    db.commit()
    return resumen(db,inv)

@router.get('')
def listar(limite:int=Query(50,ge=1,le=500), desplazamiento:int=Query(0,ge=0),db:Session=Depends(get_db)):
    return [resumen(db,i) for i in db.scalars(select(Inventario).order_by(Inventario.id.desc()).offset(desplazamiento).limit(limite))]

@router.get('/{id}')
def detalle(id:int,db:Session=Depends(get_db)):
    return resumen(db,obtener(db,id))

@router.get('/{id}/ejemplares')
def ejemplares(id:int,limite:int=Query(50,ge=1,le=500),desplazamiento:int=Query(0,ge=0),db:Session=Depends(get_db)):
    obtener(db,id)
    return [{**datos(i), 'prestado_inicial': i.prestado, 'prestado': i.prestado if i.prestado_al_cierre is None else i.prestado_al_cierre} for i in db.scalars(select(Ejemplar).where(Ejemplar.inventario_id==id).order_by(Ejemplar.id).offset(desplazamiento).limit(limite))]

@router.get('/{id}/escaneos')
def escaneos(id:int,limite:int=Query(50,ge=1,le=500),desplazamiento:int=Query(0,ge=0),db:Session=Depends(get_db)):
    obtener(db,id)
    return [datos(i) for i in db.scalars(select(Escaneo).where(Escaneo.inventario_id==id).order_by(Escaneo.id.desc()).offset(desplazamiento).limit(limite))]

@router.post('/{id}/escanear')
def escanear(id:int,s:Lectura,db:Session=Depends(get_db)):
    codigo=s.codigo_barras.strip()
    if not codigo:
        raise HTTPException(422,'Codigo requerido')
    if obtener(db,id).estado!='en_proceso':
        raise HTTPException(409,'Inventario no activo')
    db.rollback()
    k=KohaClient()
    try:
        i=k.get_item_by_barcode(codigo)
        if i and i.get('external_id')!=codigo:
            i=None
    except httpx.HTTPError:
        raise HTTPException(502,'Koha no disponible; lectura no registrada')
    finally:
        k.close()
    bloquear(db)
    inv=obtener(db,id)
    if inv.estado!='en_proceso':
        raise HTTPException(409,'Inventario no activo')
    resultado='desconocido'
    if i:
        e=db.scalar(select(Ejemplar).where(Ejemplar.inventario_id==id,Ejemplar.koha_item_id==i['item_id']))
        if not e or i.get('collection_code')!=inv.colegio or i.get('location')!=inv.ubicacion or i.get('withdrawn'):
            resultado='mal_ubicado'
        elif e.encontrado_en is not None:
            resultado='duplicado'
        else:
            resultado='prestado' if i['checked_out_date'] else 'encontrado'
            e.encontrado_en=datetime.now(timezone.utc)
    lectura=Escaneo(inventario_id=id,codigo_barras=codigo,koha_item_id=i['item_id'] if i else None,colegio_detectado=i.get('collection_code') if i else None,ubicacion_detectada=i.get('location') if i else None,resultado=resultado)
    db.add(lectura)
    db.commit()
    return {'lectura':datos(lectura),'inventario':resumen(db,inv)}

def consultar_prestamos(ids):
    if not ids:
        return {}
    k = KohaClient()
    estados = {}
    try:
        for inicio in range(0, len(ids), 50):
            grupo = ids[inicio:inicio+50]
            lote = k.get('items', params={'q': json.dumps({'item_id': {'-in': grupo}}), '_page': 1, '_per_page': 50})
            if not isinstance(lote, list):
                raise ValueError('Respuesta inválida')
            for item in lote:
                ident = item['item_id']
                fecha = item['checked_out_date']
                if type(ident) is not int or ident not in grupo or ident in estados:
                    raise ValueError('Identificador inesperado')
                if fecha is not None:
                    if not isinstance(fecha, str):
                        raise ValueError('Fecha inválida')
                    datetime.fromisoformat(fecha)
                estados[ident] = fecha is not None
            if not all(ident in estados for ident in grupo):
                raise ValueError('Ejemplares ausentes en Koha')
        return estados
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(502, 'No se pudieron verificar todos los préstamos; inventario no finalizado')
    finally:
        k.close()

@router.post('/{id}/{accion}')
def cambiar(id:int,accion:Literal['pausar','reanudar','finalizar','cancelar'],db:Session=Depends(get_db)):
    bloquear(db)
    inv=obtener(db,id)
    origen,destino={'pausar':(['en_proceso'],'pausado'),'reanudar':(['pausado'],'en_proceso'),'finalizar':(['en_proceso','pausado'],'finalizado'),'cancelar':(['en_proceso','pausado'],'cancelado')}[accion]
    if inv.estado not in origen:
        raise HTTPException(409,'Transicion no permitida')
    if accion == 'finalizar':
        # Mantener el bloqueo de escritura durante la consulta para evitar lecturas concurrentes.
        filas = list(db.scalars(select(Ejemplar).where(Ejemplar.inventario_id == id).order_by(Ejemplar.koha_item_id)))
        estados = consultar_prestamos([e.koha_item_id for e in filas])
        for e in filas:
            e.prestado_al_cierre = estados[e.koha_item_id]
        inv.fecha_verificacion_prestamos = datetime.now(timezone.utc)
    inv.estado=destino
    if destino in ('finalizado','cancelado'):
        inv.fecha_cierre=datetime.now(timezone.utc)
    db.commit()
    return resumen(db,inv)
