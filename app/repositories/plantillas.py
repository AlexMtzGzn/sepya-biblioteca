
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.plantilla import PlantillaEtiqueta
from app.schemas.plantilla import ConfiguracionPlantilla


def listar_plantillas(db: Session):

    consulta = select(PlantillaEtiqueta).order_by(
        PlantillaEtiqueta.tipo,
        PlantillaEtiqueta.nombre,
    )

    return db.scalars(consulta).all()


def obtener_plantilla(db: Session, plantilla_id: int):

    return db.get(
        PlantillaEtiqueta,
        plantilla_id,
    )


def obtener_predeterminada(db: Session, tipo: str):

    consulta = select(PlantillaEtiqueta).where(
        PlantillaEtiqueta.tipo == tipo,
        PlantillaEtiqueta.predeterminada.is_(True),
        PlantillaEtiqueta.activa.is_(True),
    )

    return db.scalars(consulta).one_or_none()


def validar_nombre(db: Session, nombre: str, excluir_id=None):

    consulta = select(PlantillaEtiqueta).where(
        PlantillaEtiqueta.nombre == nombre
    )

    if excluir_id is not None:
        consulta = consulta.where(
            PlantillaEtiqueta.id != excluir_id
        )

    if db.scalars(consulta).first() is not None:
        raise ValueError(
            "Ya existe una plantilla con ese nombre"
        )


def quitar_predeterminadas(db: Session, tipo: str):

    consulta = (
        update(PlantillaEtiqueta)
        .where(PlantillaEtiqueta.tipo == tipo)
        .values(predeterminada=False)
    )

    db.execute(consulta)


def guardar_cambios(db: Session, registro):

    try:
        db.commit()

    except IntegrityError as error:
        db.rollback()

        raise ValueError(
            "No fue posible guardar la plantilla"
        ) from error

    db.refresh(registro)

    return registro


def crear_plantilla(
    db: Session,
    configuracion: ConfiguracionPlantilla,
):

    datos = configuracion.model_dump()

    datos["nombre"] = datos["nombre"].strip()

    if not datos["nombre"]:
        raise ValueError("El nombre es obligatorio")

    validar_nombre(db, datos["nombre"])

    if datos["predeterminada"]:

        if not datos["activa"]:
            raise ValueError(
                "Una plantilla inactiva no puede ser predeterminada"
            )

        quitar_predeterminadas(db, datos["tipo"])

    registro = PlantillaEtiqueta(**datos)

    db.add(registro)

    return guardar_cambios(db, registro)


def actualizar_plantilla(
    db: Session,
    plantilla_id: int,
    configuracion: ConfiguracionPlantilla,
):

    registro = obtener_plantilla(db, plantilla_id)

    if registro is None:
        raise ValueError("Plantilla no encontrada")

    datos = configuracion.model_dump()
    datos["nombre"] = datos["nombre"].strip()

    if not datos["nombre"]:
        raise ValueError("El nombre es obligatorio")

    validar_nombre(
        db,
        datos["nombre"],
        excluir_id=plantilla_id,
    )

    if datos["tipo"] != registro.tipo:
        raise ValueError(
            "No se puede cambiar el tipo de una plantilla existente"
        )

    if registro.predeterminada and (
        not datos["activa"] or not datos["predeterminada"]
    ):
        raise ValueError(
            "Primero establece otra plantilla como predeterminada"
        )

    if datos["predeterminada"]:

        if not datos["activa"]:
            raise ValueError(
                "Una plantilla inactiva no puede ser predeterminada"
            )

        quitar_predeterminadas(db, datos["tipo"])

    for campo, valor in datos.items():
        setattr(registro, campo, valor)

    return guardar_cambios(db, registro)


def duplicar_plantilla(
    db: Session,
    plantilla_id: int,
    nuevo_nombre: str,
):

    original = obtener_plantilla(db, plantilla_id)

    if original is None:
        raise ValueError("Plantilla no encontrada")

    datos = ConfiguracionPlantilla.model_validate(
        original
    ).model_dump()

    datos["nombre"] = nuevo_nombre
    datos["predeterminada"] = False
    datos["activa"] = True

    configuracion = ConfiguracionPlantilla.model_validate(
        datos
    )

    return crear_plantilla(db, configuracion)


def desactivar_plantilla(
    db: Session,
    plantilla_id: int,
):

    registro = obtener_plantilla(db, plantilla_id)

    if registro is None:
        raise ValueError("Plantilla no encontrada")

    if registro.predeterminada:
        raise ValueError(
            "Primero establece otra plantilla como predeterminada"
        )

    registro.activa = False

    return guardar_cambios(db, registro)


def establecer_predeterminada(
    db: Session,
    plantilla_id: int,
):

    registro = obtener_plantilla(db, plantilla_id)

    if registro is None:
        raise ValueError("Plantilla no encontrada")

    if not registro.activa:
        raise ValueError(
            "La plantilla debe estar activa"
        )

    quitar_predeterminadas(db, registro.tipo)

    registro.predeterminada = True

    return guardar_cambios(db, registro)

def activar_plantilla(db, plantilla_id):
    registro = obtener_plantilla(db, plantilla_id)

    if registro is None:
        raise ValueError("Plantilla no encontrada")

    registro.activa = True

    return guardar_cambios(db, registro)


def eliminar_plantilla(db, plantilla_id):
    registro = obtener_plantilla(db, plantilla_id)

    if registro is None:
        raise ValueError("Plantilla no encontrada")

    if registro.predeterminada:
        raise ValueError(
            "Primero establece otra plantilla como predeterminada"
        )

    try:
        db.delete(registro)
        db.commit()

    except IntegrityError as error:
        db.rollback()
        raise ValueError(
            "No se puede eliminar la plantilla porque está en uso"
        ) from error