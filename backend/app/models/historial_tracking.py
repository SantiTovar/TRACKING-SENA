"""Modelo Historial de Tracking."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    # Solo para el verificador de tipos; evita imports circulares en ejecución.
    from app.models.orden_compra import OrdenCompra


class HistorialTracking(Base):
    """Registro histórico de cada hito logístico alcanzado."""

    __tablename__ = "historial_tracking"

    id: Mapped[int] = mapped_column(primary_key=True)
    orden_id: Mapped[int] = mapped_column(
        ForeignKey("orden_compra.id", ondelete="CASCADE"), nullable=False
    )
    estado: Mapped[str] = mapped_column(
        String(40), ForeignKey("estado_logistico.codigo"), nullable=False
    )
    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    observaciones: Mapped[str | None] = mapped_column(Text)
    usuario: Mapped[str | None] = mapped_column(String(100), default="sistema")

    orden: Mapped["OrdenCompra"] = relationship(
        "OrdenCompra", back_populates="historial"
    )
