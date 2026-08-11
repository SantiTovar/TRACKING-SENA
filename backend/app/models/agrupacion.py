"""Modelo Agrupación — lote de OCs relacionadas."""

from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Agrupacion(Base):
    """Agrupa múltiples OCs bajo un código de lote/embarque."""

    __tablename__ = "agrupacion"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    ordenes: Mapped[list["OrdenCompra"]] = relationship(
        "OrdenCompra", back_populates="agrupacion"
    )
