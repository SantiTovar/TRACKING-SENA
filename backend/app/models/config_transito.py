"""Modelo de configuración de días de tránsito por hito."""

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ConfigTransito(Base):
    """Días estimados por hito logístico (configurable desde admin)."""

    __tablename__ = "config_transito"

    id: Mapped[int] = mapped_column(primary_key=True)
    estado_codigo: Mapped[str] = mapped_column(
        String(40), ForeignKey("estado_logistico.codigo"), unique=True, nullable=False
    )
    dias_estimados: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
