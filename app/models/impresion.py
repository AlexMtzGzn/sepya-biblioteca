
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    JSON,
    Text,
    LargeBinary,
    Boolean,
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def fecha_utc():
    return datetime.now(timezone.utc)


class Impresion(Base):

    __tablename__ = "impresiones"

    __table_args__ = (
        CheckConstraint(
            "tipo IN ('dewey', 'barcode')",
            name="ck_impresion_tipo",
        ),
        CheckConstraint(
            "estado IN ('generado', 'impreso', 'cancelado')",
            name="ck_impresion_estado",
        ),
        CheckConstraint(
            "cantidad >= 1 AND hojas >= 1",
            name="ck_impresion_cantidad",
        ),
        CheckConstraint(
            "posicion_inicial >= 1",
            name="ck_impresion_posicion",
        ),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    tipo: Mapped[str] = mapped_column(
        String(20),
        index=True,
    )

    estado: Mapped[str] = mapped_column(
        String(20),
        default="generado",
        index=True,
    )

    modalidad: Mapped[str] = mapped_column(
        String(20),
    )

    colegio: Mapped[str] = mapped_column(
        String(30),
        index=True,
    )

    plantilla_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    plantilla_nombre: Mapped[str] = mapped_column(
        String(100),
    )

    plantilla_configuracion: Mapped[dict] = mapped_column(
        JSON,
    )

    cantidad: Mapped[int] = mapped_column(Integer)

    hojas: Mapped[int] = mapped_column(Integer)

    posicion_inicial: Mapped[int] = mapped_column(
        Integer,
        default=1,
    )

    mostrar_guias: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )

    pdf_original: Mapped[bytes] = mapped_column(
        LargeBinary,
    )

    pdf_sha256: Mapped[str] = mapped_column(
        String(64),
    )

    usuario: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    observaciones: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    creada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=fecha_utc,
        index=True,
    )

    impresa_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    cancelada_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    impresion_origen_id: Mapped[int | None] = mapped_column(
        ForeignKey("impresiones.id", ondelete="RESTRICT"),
        nullable=True,
    )

    detalles: Mapped[list["ImpresionDetalle"]] = relationship(
        back_populates="impresion",
        order_by="ImpresionDetalle.orden",
        cascade="save-update, merge",
    )

    eventos: Mapped[list["ImpresionEvento"]] = relationship(
        back_populates="impresion",
        order_by="ImpresionEvento.id",
        cascade="save-update, merge",
    )

    @property
    def folio(self):
        return f"IMP-{self.id:06d}"


class ImpresionDetalle(Base):

    __tablename__ = "impresiones_detalle"

    __table_args__ = (
        UniqueConstraint(
            "impresion_id",
            "orden",
            name="uq_impresion_detalle_orden",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    impresion_id: Mapped[int] = mapped_column(
        ForeignKey(
            "impresiones.id",
            ondelete="RESTRICT",
        ),
        index=True,
    )

    orden: Mapped[int] = mapped_column(Integer)

    koha_item_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    codigo_barras: Mapped[str] = mapped_column(
        String(128),
        index=True,
    )

    colegio: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
        index=True,
    )

    ubicacion: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    signatura: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    clasificacion: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    datos_ejemplar: Mapped[dict] = mapped_column(JSON)

    impresion: Mapped["Impresion"] = relationship(
        back_populates="detalles",
    )


class ImpresionEvento(Base):

    __tablename__ = "impresiones_eventos"

    __table_args__ = (
        CheckConstraint(
            "accion IN ('generado', 'impreso', "
            "'cancelado', 'reimpreso')",
            name="ck_impresion_evento_accion",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    impresion_id: Mapped[int] = mapped_column(
        ForeignKey(
            "impresiones.id",
            ondelete="RESTRICT",
        ),
        index=True,
    )

    accion: Mapped[str] = mapped_column(
        String(30),
    )

    usuario: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    observaciones: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    creada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=fecha_utc,
    )

    impresion: Mapped["Impresion"] = relationship(
        back_populates="eventos",
    )
