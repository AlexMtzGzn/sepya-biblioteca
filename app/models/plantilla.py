from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def fecha_utc():
    return datetime.now(timezone.utc)


class PlantillaEtiqueta(Base):

    __tablename__ = "plantillas_etiquetas"

    __table_args__ = (
        CheckConstraint(
            "tipo IN ('dewey', 'barcode')",
            name="ck_plantilla_tipo",
        ),
        CheckConstraint(
            "papel IN ('carta', 'a4', 'rollo')",
            name="ck_plantilla_papel",
        ),
        CheckConstraint(
            "ancho > 0 AND alto > 0",
            name="ck_plantilla_dimensiones",
        ),
        CheckConstraint(
            "columnas >= 1 AND filas >= 1",
            name="ck_plantilla_distribucion",
        ),
        CheckConstraint(
            "margen_superior >= 0 AND margen_izquierdo >= 0",
            name="ck_plantilla_margenes",
        ),
        CheckConstraint(
            "separacion_x >= 0 AND separacion_y >= 0",
            name="ck_plantilla_separacion",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    nombre: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )

    tipo: Mapped[str] = mapped_column(String(20))
    papel: Mapped[str] = mapped_column(
        String(20), default="carta"
    )

    ancho: Mapped[float] = mapped_column(Float)
    alto: Mapped[float] = mapped_column(Float)

    columnas: Mapped[int] = mapped_column(Integer)
    filas: Mapped[int] = mapped_column(Integer)

    margen_superior: Mapped[float] = mapped_column(Float)
    margen_izquierdo: Mapped[float] = mapped_column(Float)

    separacion_x: Mapped[float] = mapped_column(
        Float, default=2
    )

    separacion_y: Mapped[float] = mapped_column(
        Float, default=3
    )

    tamano_logo: Mapped[float] = mapped_column(
        Float, default=10
    )

    fuente_principal: Mapped[float] = mapped_column(
        Float, default=14
    )

    fuente_secundaria: Mapped[float] = mapped_column(
        Float, default=11
    )

    altura_barcode: Mapped[float] = mapped_column(
        Float, default=10
    )

    ancho_barra: Mapped[float] = mapped_column(
        Float, default=0.33
    )

    mostrar_logo: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    mostrar_colegio: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    mostrar_ubicacion: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    mostrar_guias: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    predeterminada: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    activa: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    creada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=fecha_utc,
    )

    actualizada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=fecha_utc,
        onupdate=fecha_utc,
    )
