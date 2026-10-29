"""Modelo Proveedor."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    # Solo para el verificador de tipos; evita imports circulares en ejecución.
    from app.models.orden_compra import OrdenCompra


class Proveedor(Base):
    """Proveedor o CEDI de origen."""

    __tablename__ = "proveedor"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    pais: Mapped[str] = mapped_column(String(100), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    ordenes: Mapped[list["OrdenCompra"]] = relationship(
        "OrdenCompra", back_populates="proveedor"
    )
