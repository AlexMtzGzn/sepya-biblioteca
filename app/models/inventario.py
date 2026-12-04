from datetime import datetime, timezone
from sqlalchemy import String, Integer, DateTime, ForeignKey, CheckConstraint, UniqueConstraint, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base


def ahora():
    return datetime.now(timezone.utc)


class Inventario(Base):
    __tablename__ = "inventarios"
    __table_args__ = (
        CheckConstraint("estado IN ('en_proceso','pausado','finalizado','cancelado')"),
        CheckConstraint("(colegio = 'CMV' AND ubicacion IN ('PRE','ELE','HS')) OR (colegio = 'CSF' AND ubicacion = 'HS')"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(150))
    colegio: Mapped[str] = mapped_column(String(3))
    ubicacion: Mapped[str] = mapped_column(String(3))
    estado: Mapped[str] = mapped_column(String(20), default="en_proceso")
    fecha_inicio: Mapped[datetime] = mapped_column(DateTime, default=ahora)
    fecha_cierre: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_verificacion_prestamos: Mapped[datetime | None] = mapped_column(DateTime)


class InventarioEjemplar(Base):
    __tablename__ = "inventarios_ejemplares"
    __table_args__ = (UniqueConstraint("inventario_id", "koha_item_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    inventario_id: Mapped[int] = mapped_column(ForeignKey("inventarios.id", ondelete="RESTRICT"), index=True)
    koha_item_id: Mapped[int] = mapped_column(Integer)
    biblio_id: Mapped[int] = mapped_column(Integer)
    codigo_barras: Mapped[str | None] = mapped_column(String(128), index=True)
    colegio: Mapped[str] = mapped_column(String(3))
    ubicacion: Mapped[str] = mapped_column(String(3))
    signatura: Mapped[str | None] = mapped_column(String(255))
    titulo: Mapped[str | None] = mapped_column(String)
    subtitulo: Mapped[str | None] = mapped_column(String)
    autor: Mapped[str | None] = mapped_column(String)
    isbn: Mapped[str | None] = mapped_column(String)
    prestado: Mapped[bool] = mapped_column(Boolean, default=False)
    prestado_al_cierre: Mapped[bool | None] = mapped_column(Boolean)
    encontrado_en: Mapped[datetime | None] = mapped_column(DateTime)


class InventarioEscaneo(Base):
    __tablename__ = "inventarios_escaneos"
    __table_args__ = (CheckConstraint("resultado IN ('encontrado','duplicado','mal_ubicado','desconocido','prestado')"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    inventario_id: Mapped[int] = mapped_column(ForeignKey("inventarios.id", ondelete="RESTRICT"), index=True)
    codigo_barras: Mapped[str] = mapped_column(String(128))
    koha_item_id: Mapped[int | None] = mapped_column(Integer)
    colegio_detectado: Mapped[str | None] = mapped_column(String(32))
    ubicacion_detectada: Mapped[str | None] = mapped_column(String(32))
    resultado: Mapped[str] = mapped_column(String(20))
    fecha: Mapped[datetime] = mapped_column(DateTime, default=ahora)
