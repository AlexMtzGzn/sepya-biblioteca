from datetime import timezone, date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import func
from hashlib import sha256
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, defer
from app.db.database import get_db
from app.models.impresion import Impresion, ImpresionDetalle, ImpresionEvento
from app.repositories.impresiones import cambiar_estado

router = APIRouter(prefix="/impresiones", tags=["Historial de impresiones"])

class SolicitudEstado(BaseModel):
    observaciones: str | None = Field(default=None, max_length=1000)

def fecha_iso(v):
    return None if v is None else v.replace(tzinfo=v.tzinfo or timezone.utc).isoformat()

def serializar(r):
    return dict(id=r.id, folio=r.folio, tipo=r.tipo, estado=r.estado,
        modalidad=r.modalidad, colegio=r.colegio, plantilla=r.plantilla_nombre,
        cantidad=r.cantidad, hojas=r.hojas, creada_en=fecha_iso(r.creada_en),
        impresa_en=fecha_iso(r.impresa_en), cancelada_en=fecha_iso(r.cancelada_en),
        observaciones=r.observaciones, usuario=r.usuario,
        impresion_origen_id=r.impresion_origen_id)

def buscar(db, id):
    r = db.get(Impresion, id)
    if r is None:
        raise HTTPException(404, "Impresión no encontrada")
    return r

def filtrar_fecha(q, desde, hasta):
    if desde and hasta and desde > hasta:
        raise HTTPException(422, "El intervalo de fechas no es válido")
    zona = ZoneInfo("America/Mexico_City")
    def utc(d):
        return datetime.combine(d, time.min, zona).astimezone(timezone.utc).replace(tzinfo=None)
    if desde: q = q.where(Impresion.creada_en >= utc(desde))
    if hasta:
        if hasta == date.max: raise HTTPException(422, "Fecha final fuera de rango")
        q = q.where(Impresion.creada_en < utc(hasta + timedelta(days=1)))
    return q

@router.get("/resumen")
def resumen_historial(desde: date | None = None, hasta: date | None = None,
    tipo: Literal["dewey", "barcode"] | None = None,
    colegio: str | None = None, barcode: str | None = None,
    db: Session = Depends(get_db)):
    q = select(Impresion.estado, func.count(Impresion.id)).group_by(Impresion.estado)
    q = filtrar_fecha(q, desde, hasta)
    if tipo: q = q.where(Impresion.tipo == tipo)
    if colegio: q = q.where(Impresion.detalles.any(ImpresionDetalle.colegio == colegio))
    if barcode: q = q.where(Impresion.detalles.any(ImpresionDetalle.codigo_barras == barcode))
    resultado = dict(generado=0, impreso=0, cancelado=0)
    resultado.update(dict(db.execute(q).all()))
    return resultado

@router.get("")
def listar(tipo: Literal["dewey", "barcode"] | None = None,
    estado: Literal["generado", "impreso", "cancelado"] | None = None,
    colegio: str | None = None, barcode: str | None = None,
    desde: date | None = None, hasta: date | None = None,
    limite: int = Query(50, ge=1, le=500), desplazamiento: int = Query(0, ge=0),
    db: Session = Depends(get_db)):
    q = filtrar_fecha(select(Impresion).options(defer(Impresion.pdf_original)), desde, hasta)
    if tipo: q = q.where(Impresion.tipo == tipo)
    if estado: q = q.where(Impresion.estado == estado)
    if colegio: q = q.where(Impresion.detalles.any(ImpresionDetalle.colegio == colegio))
    if barcode: q = q.where(Impresion.detalles.any(ImpresionDetalle.codigo_barras == barcode))
    return [serializar(r) for r in db.scalars(q.order_by(Impresion.id.desc()).offset(desplazamiento).limit(limite))]

@router.get("/{impresion_id}")
def detalle(impresion_id: int, db: Session = Depends(get_db)):
    r = buscar(db, impresion_id)
    return dict(serializar(r), configuracion=r.plantilla_configuracion,
        ejemplares=[dict(barcode=d.codigo_barras, colegio=d.colegio, ubicacion=d.ubicacion, signatura=d.signatura) for d in r.detalles],
        eventos=[dict(accion=e.accion, fecha=fecha_iso(e.creada_en), observaciones=e.observaciones) for e in r.eventos])

def verificar(r):
    if sha256(r.pdf_original).hexdigest() != r.pdf_sha256:
        raise HTTPException(500, "PDF dañado")

@router.get("/{impresion_id}/pdf")
def pdf(impresion_id: int, db: Session = Depends(get_db)):
    r = buscar(db, impresion_id)
    verificar(r)
    return Response(r.pdf_original, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{r.folio}.pdf"', "Cache-Control":"no-store"})

def estado_nuevo(db, id, estado, solicitud):
    buscar(db, id)
    try:
        return serializar(cambiar_estado(db=db, impresion_id=id, nuevo_estado=estado, observaciones=solicitud.observaciones))
    except ValueError as e:
        raise HTTPException(409, str(e)) from e

@router.post("/{impresion_id}/confirmar")
def confirmar(impresion_id: int, solicitud: SolicitudEstado, db: Session = Depends(get_db)):
    return estado_nuevo(db, impresion_id, "impreso", solicitud)

@router.post("/{impresion_id}/cancelar")
def cancelar(impresion_id: int, solicitud: SolicitudEstado, db: Session = Depends(get_db)):
    return estado_nuevo(db, impresion_id, "cancelado", solicitud)

@router.post("/{impresion_id}/reimprimir", status_code=201)
def reimprimir(impresion_id: int, solicitud: SolicitudEstado, db: Session = Depends(get_db)):
    r = buscar(db, impresion_id)
    if r.estado == "cancelado": raise HTTPException(409, "Impresión cancelada")
    if not (solicitud.observaciones or "").strip(): raise HTTPException(422, "Indica el motivo")
    verificar(r)
    campos = "tipo colegio plantilla_id plantilla_nombre plantilla_configuracion cantidad hojas posicion_inicial mostrar_guias pdf_original pdf_sha256".split()
    n = Impresion(**{c:getattr(r,c) for c in campos}, estado="generado", modalidad="reimpresion", impresion_origen_id=r.id, observaciones=solicitud.observaciones)
    try:
        db.add(n); db.flush()
        campos = "orden koha_item_id codigo_barras colegio ubicacion signatura clasificacion datos_ejemplar".split()
        for d in r.detalles:
            db.add(ImpresionDetalle(impresion_id=n.id, **{c:getattr(d,c) for c in campos}))
        db.add(ImpresionEvento(impresion_id=n.id, accion="generado", observaciones=f"Reimpresión de {r.folio}"))
        db.add(ImpresionEvento(impresion_id=r.id, accion="reimpreso", observaciones=f"Nuevo folio: {n.folio}"))
        db.commit(); db.refresh(n)
        return serializar(n)
    except Exception:
        db.rollback(); raise
