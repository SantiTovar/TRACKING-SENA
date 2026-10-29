"""Modelo Estado Logístico — catálogo referencial de hitos válidos."""

from sqlalchemy import SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EstadoLogistico(Base):
    """Catálogo de estados logísticos válidos.

    Espejo en base de datos de app.config.ESTADOS_LOGISTICOS, que sigue
    siendo la fuente de verdad para orden, ícono y nombre usados en la app.
    Esta tabla existe para que orden_compra.estado_actual y
    historial_tracking.estado tengan una referencia real (FK) que valide
    la integridad, igual que documenta database/init.sql.
    """

    __tablename__ = "estado_logistico"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    orden_secuencial: Mapped[int] = mapped_column(
        SmallInteger, unique=True, nullable=False
    )
    descripcion: Mapped[str | None] = mapped_column(Text)
