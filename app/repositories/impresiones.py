
from datetime import datetime, timezone
from hashlib import sha256
from math import ceil

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.impresion import (
    Impresion,
    ImpresionDetalle,
    ImpresionEvento,
)

from app.schemas.plantilla import ConfiguracionPlantilla


def registrar_impresion(
    db: Session,
    items: list[dict],
    plantilla: ConfiguracionPlantilla,
    plantilla_id: int | None,
    pdf: bytes,
    posicion: int = 1,
    guias: bool | None = None,
    modalidad: str = "individual",
    usuario: str | None = None,
):

    if not items:
        raise ValueError("No hay ejemplares para registrar")

    if not pdf.startswith(b"%PDF-"):
        raise ValueError("El documento no es un PDF válido")

    if not 1 <= posicion <= plantilla.capacidad:
        raise ValueError("Posición inicial no válida")

    colegios = {
        item.get("collection_code") or "SIN_COLEGIO"
        for item in items
    }

    colegio = (
        next(iter(colegios))
        if len(colegios) == 1
        else "MIXTO"
    )

    cantidad = len(items)

    hojas = ceil(
        (cantidad + posicion - 1)
        / plantilla.capacidad
    )

    mostrar_guias = (
        plantilla.mostrar_guias
        if guias is None
        else guias
    )

    registro = Impresion(
        tipo=plantilla.tipo,
        estado="generado",
        modalidad=modalidad,
        colegio=colegio,
        plantilla_id=plantilla_id,
        plantilla_nombre=plantilla.nombre,
        plantilla_configuracion=plantilla.model_dump(
            mode="json"
        ),
        cantidad=cantidad,
        hojas=hojas,
        posicion_inicial=posicion,
        mostrar_guias=mostrar_guias,
        pdf_original=pdf,
        pdf_sha256=sha256(pdf).hexdigest(),
        usuario=usuario,
    )

    try:

        db.add(registro)
        db.flush()

        for orden, item in enumerate(items, start=1):

            detalle = ImpresionDetalle(
                impresion_id=registro.id,
                orden=orden,
                koha_item_id=item.get("item_id"),
                codigo_barras=str(item["external_id"]),
                colegio=item.get("collection_code"),
                ubicacion=item.get("location"),
                signatura=item.get("callnumber"),
                clasificacion=item.get("call_number_source"),
                datos_ejemplar=item.copy(),
            )

            db.add(detalle)

        evento = ImpresionEvento(
            impresion_id=registro.id,
            accion="generado",
            usuario=usuario,
            observaciones="Documento PDF generado",
        )

        db.add(evento)

        db.commit()
        db.refresh(registro)

        return registro

    except Exception:

        db.rollback()
        raise


def obtener_impresion(
    db: Session,
    impresion_id: int,
):

    return db.get(Impresion, impresion_id)


def listar_impresiones(
    db: Session,
    tipo: str | None = None,
    estado: str | None = None,
    colegio: str | None = None,
    limite: int = 100,
    desplazamiento: int = 0,
):

    consulta = select(Impresion)

    if tipo:
        consulta = consulta.where(
            Impresion.tipo == tipo
        )

    if estado:
        consulta = consulta.where(
            Impresion.estado == estado
        )

    if colegio:

        consulta = consulta.where(
            Impresion.detalles.any(
                ImpresionDetalle.colegio == colegio
            )
        )

    consulta = (
        consulta
        .order_by(Impresion.id.desc())
        .offset(desplazamiento)
        .limit(limite)
    )

    return db.scalars(consulta).all()


def cambiar_estado(
    db: Session,
    impresion_id: int,
    nuevo_estado: str,
    usuario: str | None = None,
    observaciones: str | None = None,
):

    registro = obtener_impresion(
        db,
        impresion_id,
    )

    if registro is None:
        raise ValueError("Impresión no encontrada")

    if nuevo_estado not in {"impreso", "cancelado"}:
        raise ValueError("Estado no válido")

    if registro.estado != "generado":
        raise ValueError(
            "Solo se pueden confirmar o cancelar "
            "impresiones pendientes"
        )

    fecha = datetime.now(timezone.utc)

    valores = {
        "estado": nuevo_estado,
        "observaciones": observaciones,
    }

    if nuevo_estado == "impreso":
        valores["impresa_en"] = fecha

    if nuevo_estado == "cancelado":
        valores["cancelada_en"] = fecha

    try:

        resultado = db.execute(
            update(Impresion)
            .where(
                Impresion.id == impresion_id,
                Impresion.estado == "generado",
            )
            .values(**valores)
        )

        if resultado.rowcount != 1:

            raise ValueError(
                "El estado de la impresión ya cambió"
            )

        evento = ImpresionEvento(
            impresion_id=impresion_id,
            accion=nuevo_estado,
            usuario=usuario,
            observaciones=observaciones,
        )

        db.add(evento)
        db.commit()
        db.refresh(registro)

        return registro

    except Exception:

        db.rollback()
        raise
