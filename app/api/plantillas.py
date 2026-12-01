
from typing import Literal

from fastapi.responses import Response

from app.services.etiquetas import generar_pdf
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.plantilla import ConfiguracionPlantilla

from app.repositories.plantillas import (
    listar_plantillas,
    obtener_plantilla,
    crear_plantilla,
    actualizar_plantilla,
    duplicar_plantilla,
    desactivar_plantilla,
    establecer_predeterminada,
)


router = APIRouter(
    prefix="/plantillas",
    tags=["Plantillas"],
)


class SolicitudDuplicar(BaseModel):

    nombre: str = Field(
        min_length=1,
        max_length=100,
    )


class PlantillaRespuesta(ConfiguracionPlantilla):

    id: int


def serializar(registro):

    return PlantillaRespuesta.model_validate(registro)


def buscar_o_error(db, plantilla_id):

    registro = obtener_plantilla(db, plantilla_id)

    if registro is None:
        raise HTTPException(
            status_code=404,
            detail="Plantilla no encontrada",
        )

    return registro


@router.get(
    "",
    response_model=list[PlantillaRespuesta],
)
def listar(db: Session = Depends(get_db)):

    return [
        serializar(p)
        for p in listar_plantillas(db)
    ]


@router.get(
    "/{plantilla_id}",
    response_model=PlantillaRespuesta,
)
def consultar(
    plantilla_id: int,
    db: Session = Depends(get_db),
):

    registro = buscar_o_error(db, plantilla_id)

    return serializar(registro)


@router.post(
    "",
    response_model=PlantillaRespuesta,
    status_code=201,
)
def crear(
    configuracion: ConfiguracionPlantilla,
    db: Session = Depends(get_db),
):

    try:

        registro = crear_plantilla(
            db,
            configuracion,
        )

        return serializar(registro)

    except ValueError as error:

        db.rollback()

        raise HTTPException(
            status_code=422,
            detail=str(error),
        )


@router.put(
    "/{plantilla_id}",
    response_model=PlantillaRespuesta,
)
def actualizar(
    plantilla_id: int,
    configuracion: ConfiguracionPlantilla,
    db: Session = Depends(get_db),
):

    buscar_o_error(db, plantilla_id)

    try:

        registro = actualizar_plantilla(
            db,
            plantilla_id,
            configuracion,
        )

        return serializar(registro)

    except ValueError as error:

        db.rollback()

        raise HTTPException(
            status_code=422,
            detail=str(error),
        )


@router.post(
    "/{plantilla_id}/duplicar",
    response_model=PlantillaRespuesta,
    status_code=201,
)
def duplicar(
    plantilla_id: int,
    solicitud: SolicitudDuplicar,
    db: Session = Depends(get_db),
):

    buscar_o_error(db, plantilla_id)

    try:

        registro = duplicar_plantilla(
            db,
            plantilla_id,
            solicitud.nombre,
        )

        return serializar(registro)

    except ValueError as error:

        db.rollback()

        raise HTTPException(
            status_code=422,
            detail=str(error),
        )


@router.post(
    "/{plantilla_id}/desactivar",
    response_model=PlantillaRespuesta,
)
def desactivar(
    plantilla_id: int,
    db: Session = Depends(get_db),
):

    buscar_o_error(db, plantilla_id)

    try:

        registro = desactivar_plantilla(
            db,
            plantilla_id,
        )

        return serializar(registro)

    except ValueError as error:

        db.rollback()

        raise HTTPException(
            status_code=422,
            detail=str(error),
        )


@router.post(
    "/{plantilla_id}/predeterminada",
    response_model=PlantillaRespuesta,
)
def predeterminada(
    plantilla_id: int,
    db: Session = Depends(get_db),
):

    buscar_o_error(db, plantilla_id)

    try:

        registro = establecer_predeterminada(
            db,
            plantilla_id,
        )

        return serializar(registro)

    except ValueError as error:

        db.rollback()

        raise HTTPException(
            status_code=422,
            detail=str(error),
        )
class SolicitudVistaPrevia(BaseModel):

    configuracion: ConfiguracionPlantilla

    colegio: Literal["CMV", "CSF"] = "CMV"

    modo: Literal["hoja", "individual"] = "hoja"


@router.post("/vista-previa/pdf")
def vista_previa_pdf(solicitud: SolicitudVistaPrevia):

    datos = solicitud.configuracion.model_dump()

    # Permitir la vista previa de plantillas inactivas.
    # No modifica la configuración almacenada.
    datos["activa"] = True

    if solicitud.modo == "individual":

        datos.update(
            papel="rollo",
            columnas=1,
            filas=1,
            margen_superior=0,
            margen_izquierdo=0,
            separacion_x=0,
            separacion_y=0,
        )

    configuracion = ConfiguracionPlantilla.model_validate(datos)

    ejemplar = {
        "external_id": "1",
        "collection_code": solicitud.colegio,
        "location": "HS",
        "callnumber": "516 EMB",
        "call_number_source": "ddc",
    }

    cantidad = configuracion.capacidad

    try:

        pdf = generar_pdf(
            items=[ejemplar.copy() for _ in range(cantidad)],
            plantilla=configuracion,
            posicion_inicial=1,
        )

        return Response(
            content=pdf.getvalue(),
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    'inline; filename="vista_previa.pdf"',
                "Cache-Control": "no-store",
            },
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

    except FileNotFoundError:

        raise HTTPException(
            status_code=500,
            detail="No se encontro el escudo institucional.",
        )
from app.repositories.plantillas import (
    activar_plantilla,
    eliminar_plantilla,
)


@router.post(
    "/{plantilla_id}/activar",
    response_model=PlantillaRespuesta,
)
def activar(
    plantilla_id: int,
    db: Session = Depends(get_db),
):
    buscar_o_error(db, plantilla_id)

    try:
        return serializar(
            activar_plantilla(db, plantilla_id)
        )

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )


@router.delete(
    "/{plantilla_id}",
    status_code=204,
    response_class=Response,
)
def eliminar(
    plantilla_id: int,
    db: Session = Depends(get_db),
):
    buscar_o_error(db, plantilla_id)

    try:
        eliminar_plantilla(db, plantilla_id)
        return Response(status_code=204)

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )