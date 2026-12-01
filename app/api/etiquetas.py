from app.core.institucional import validar_filtros

from typing import Literal

import httpx

from fastapi import (
    APIRouter,
    HTTPException,
    Query,
    Depends,
)
from fastapi.responses import Response

from sqlalchemy.orm import Session
from sqlalchemy.exc import MultipleResultsFound
from pydantic import ValidationError

from app.db.database import get_db
from app.repositories.plantillas import (
    obtener_plantilla,
    obtener_predeterminada,
)
from app.schemas.plantilla import ConfiguracionPlantilla
from app.services.koha_client import KohaClient
from app.services.etiquetas import generar_pdf

from app.repositories.impresiones import registrar_impresion
from sqlalchemy.exc import SQLAlchemyError


router = APIRouter(
    prefix="/etiquetas",
    tags=["Etiquetas"],
)


@router.get("/{tipo}")
def descargar_etiqueta(
    tipo: Literal["dewey", "barcode"],
    barcode: str = Query(..., min_length=1),
    posicion: int = Query(1, ge=1),
    plantilla_id: int | None = Query(None, ge=1),
    guias: bool | None = None,
    db: Session = Depends(get_db),
):

    try:

        if plantilla_id is None:
            registro = obtener_predeterminada(db, tipo)
        else:
            registro = obtener_plantilla(db, plantilla_id)

    except MultipleResultsFound:
        raise HTTPException(
            status_code=409,
            detail="Existen varias plantillas predeterminadas",
        )

    if registro is None or not registro.activa:
        raise HTTPException(
            status_code=404,
            detail="Plantilla activa no encontrada",
        )

    if registro.tipo != tipo:
        raise HTTPException(
            status_code=422,
            detail="La plantilla no corresponde al tipo solicitado",
        )

    try:

        plantilla = ConfiguracionPlantilla.model_validate(
            registro
        )

    except ValidationError:
        raise HTTPException(
            status_code=422,
            detail="La configuracion de la plantilla no es valida",
        )

    if posicion > plantilla.capacidad:
        raise HTTPException(
            status_code=422,
            detail="Posicion fuera de la hoja",
        )

    koha = KohaClient()

    try:

        libro = koha.get_book_by_barcode(barcode)

        if libro is None:
            raise HTTPException(
                status_code=404,
                detail="Ejemplar no encontrado",
            )

        pdf = generar_pdf(
            items=[libro["item"]],
            plantilla=plantilla,
            posicion_inicial=posicion,
            guias=guias,
        )

        impresion = registrar_impresion(
            db=db,
            items=[libro["item"]],
            plantilla=plantilla,
            plantilla_id=registro.id,
            pdf=pdf.getvalue(),
            posicion=posicion,
            guias=guias,
            modalidad="individual",
        )

        return Response(
            content=pdf.getvalue(),
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'inline; filename="etiqueta_{tipo}.pdf"'
            },
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Error de comunicacion con Koha",
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="Falta un logotipo institucional",
        )

    finally:
        koha.close()


# =====================================================
# IMPRESIÓN MASIVA DE ETIQUETAS
# =====================================================

from pydantic import BaseModel, Field, field_validator


class SolicitudLote(BaseModel):

    barcodes: list[str] = Field(
        min_length=1,
        max_length=500,
    )

    @field_validator("barcodes")
    @classmethod
    def normalizar_barcodes(cls, valores):

        codigos = list(dict.fromkeys(
            codigo.strip()
            for codigo in valores
            if codigo.strip()
        ))

        if not codigos:
            raise ValueError(
                "Introduce al menos un código de barras"
            )

        if any(len(codigo) > 128 for codigo in codigos):
            raise ValueError(
                "Código de barras demasiado largo"
            )

        return codigos


class SolicitudPDFLote(SolicitudLote):

    tipo: Literal["dewey", "barcode"]

    plantilla_id: int | None = Field(
        default=None,
        ge=1,
    )

    posicion: int = Field(
        default=1,
        ge=1,
    )

    guias: bool | None = None


@router.post("/lote/validar")
def validar_lote(solicitud: SolicitudLote):

    encontrados = []
    inexistentes = []

    koha = KohaClient()

    try:

        for barcode in solicitud.barcodes:

            item = koha.get_item_by_barcode(barcode)

            if item is None:
                inexistentes.append(barcode)
                continue

            encontrados.append({
                "barcode": item.get("external_id"),
                "item_id": item.get("item_id"),
                "colegio": item.get("collection_code"),
                "ubicacion": item.get("location"),
                "signatura": item.get("callnumber"),
                "clasificacion": item.get(
                    "call_number_source"
                ),
            })

        return {
            "total": len(solicitud.barcodes),
            "total_encontrados": len(encontrados),
            "total_inexistentes": len(inexistentes),
            "encontrados": encontrados,
            "inexistentes": inexistentes,
        }

    except httpx.HTTPError:

        raise HTTPException(
            status_code=502,
            detail="Error de comunicación con Koha",
        )

    finally:
        koha.close()


@router.get("/lote/buscar")
def buscar_lote(colegio: str = "", ubicacion: str = "",
                pagina: int = Query(1, ge=1), limite: int = Query(50, ge=1, le=100)):
    ubicacion = validar_filtros(colegio, ubicacion)
    filtros = {k:v for k,v in {"collection_code": colegio, "location": ubicacion}.items() if v}
    koha = KohaClient()
    try:
        return koha.buscar_ejemplares(filtros, pagina, limite)
    except httpx.HTTPError:
        raise HTTPException(502, "Error de comunicación con Koha")
    finally:
        koha.close()

@router.post("/lote/antecedentes")
def antecedentes(solicitud: SolicitudLote, db: Session = Depends(get_db)):
    from sqlalchemy import select
    from app.models.impresion import Impresion, ImpresionDetalle
    q = select(ImpresionDetalle.codigo_barras, Impresion.tipo, Impresion.estado, Impresion.id).join(
        Impresion, Impresion.id == ImpresionDetalle.impresion_id).where(
        ImpresionDetalle.codigo_barras.in_(solicitud.barcodes)).order_by(Impresion.id.desc())
    resultado = {}
    for codigo, tipo, estado, id in db.execute(q):
        resultado.setdefault(codigo, {}).setdefault(tipo, {"estado": estado, "folio": f"IMP-{id:06d}"})
    return resultado

@router.post("/lote/vista-previa")
def vista_previa_lote(solicitud: SolicitudPDFLote, db: Session = Depends(get_db)):
    return _generar_lote(solicitud, db, False)

@router.post("/lote/pdf")
def generar_pdf_lote(
    solicitud: SolicitudPDFLote,
    db: Session = Depends(get_db),
):
    return _generar_lote(solicitud, db, True)

def _generar_lote(solicitud, db, registrar):

    try:

        if solicitud.plantilla_id is None:

            registro = obtener_predeterminada(
                db,
                solicitud.tipo,
            )

        else:

            registro = obtener_plantilla(
                db,
                solicitud.plantilla_id,
            )

    except MultipleResultsFound:

        raise HTTPException(
            status_code=409,
            detail="Existen varias plantillas predeterminadas",
        )

    if registro is None or not registro.activa:

        raise HTTPException(
            status_code=404,
            detail="Plantilla activa no encontrada",
        )

    if registro.tipo != solicitud.tipo:

        raise HTTPException(
            status_code=422,
            detail="La plantilla no corresponde al tipo solicitado",
        )

    try:

        plantilla = ConfiguracionPlantilla.model_validate(
            registro
        )

    except ValidationError:

        raise HTTPException(
            status_code=422,
            detail="Configuración de plantilla no válida",
        )

    if solicitud.posicion > plantilla.capacidad:

        raise HTTPException(
            status_code=422,
            detail="Posición inicial fuera de la hoja",
        )

    items = []
    errores = []

    koha = KohaClient()

    try:

        for barcode in solicitud.barcodes:

            item = koha.get_item_by_barcode(barcode)

            if item is None:

                errores.append(
                    f"{barcode}: ejemplar no encontrado"
                )

                continue

            if solicitud.tipo == "dewey":

                signatura = (
                    item.get("callnumber") or ""
                ).strip()

                clasificacion = item.get(
                    "call_number_source"
                )

                if not signatura:

                    errores.append(
                        f"{barcode}: sin signatura topográfica"
                    )

                    continue

                if clasificacion and clasificacion != "ddc":

                    errores.append(
                        f"{barcode}: no utiliza Dewey"
                    )

                    continue

            items.append(item)

        if errores:

            raise HTTPException(
                status_code=422,
                detail="; ".join(errores),
            )

        pdf = generar_pdf(
            items=items,
            plantilla=plantilla,
            posicion_inicial=solicitud.posicion,
            guias=solicitud.guias,
        )

        if not registrar:
            return Response(pdf.getvalue(), media_type="application/pdf", headers={
                "Cache-Control": "no-store", "Content-Disposition": 'inline; filename="vista_previa.pdf"'})
        impresion = registrar_impresion(
            db=db,
            items=items,
            plantilla=plantilla,
            plantilla_id=registro.id,
            pdf=pdf.getvalue(),
            posicion=solicitud.posicion,
            guias=solicitud.guias,
            modalidad="masiva",
        )
        return Response(
            content=pdf.getvalue(),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'inline; filename="{impresion.folio}.pdf"',
                "X-Impresion-ID": str(impresion.id),
                "X-Impresion-Folio": impresion.folio,
                "Cache-Control": "no-store",
            },
        )

    except httpx.HTTPError:

        raise HTTPException(
            status_code=502,
            detail="Error de comunicación con Koha",
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

    except FileNotFoundError:

        raise HTTPException(
            status_code=500,
            detail="Falta un logotipo institucional",
        )

    finally:
        koha.close()
