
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
