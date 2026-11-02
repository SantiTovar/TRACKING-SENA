"""Modelo CuentaServicio — cuentas del servicio web de registro e inicio de sesión.

Se guardan en una tabla aparte de ``usuario`` a propósito: quien se registre
por la API pública NO obtiene acceso al panel administrador de TrackOC.
"""

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CuentaServicio(Base):
    """Cuenta creada mediante el servicio web ``/api/acceso/registro``."""

    __tablename__ = "cuenta_servicio"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
