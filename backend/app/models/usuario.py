"""Modelo Usuario — cuentas para acceder al panel administrador."""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

# Roles del sistema: el administrador opera todo; el usuario solo consulta.
ROL_ADMINISTRADOR = "administrador"
ROL_USUARIO = "usuario"
ROLES = (ROL_ADMINISTRADOR, ROL_USUARIO)


class Usuario(Base):
    """Cuenta de acceso al panel administrador y al cuadro general."""

    __tablename__ = "usuario"
    __table_args__ = (
        CheckConstraint(f"rol IN {ROLES}", name="ck_usuario_rol"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    nombre_completo: Mapped[str] = mapped_column(String(150), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    rol: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ROL_ADMINISTRADOR,
        server_default=ROL_ADMINISTRADOR,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
