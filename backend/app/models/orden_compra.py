"""Modelo Orden de Compra."""

from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OrdenCompra(Base):
    """Orden de compra empresarial con estado logístico actual."""

    __tablename__ = "orden_compra"

    id: Mapped[int] = mapped_column(primary_key=True)
    numero_oc: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    fecha_creacion: Mapped[date] = mapped_column(Date, nullable=False)
    tienda_id: Mapped[int] = mapped_column(ForeignKey("tienda.id"), nullable=False)
    proveedor_id: Mapped[int] = mapped_column(
        ForeignKey("proveedor.id"), nullable=False
    )
    agrupacion_id: Mapped[int | None] = mapped_column(
        ForeignKey("agrupacion.id"), nullable=True
    )
    unidades: Mapped[int | None] = mapped_column(Integer, default=0)
    tipo_mercancia: Mapped[str | None] = mapped_column(String(150))
    valor_declarado: Mapped[float | None] = mapped_column(Numeric(14, 2))
    estado_actual: Mapped[str] = mapped_column(
        String(40), ForeignKey("estado_logistico.codigo"), default="CREACION"
    )
    dias_transito_estimado: Mapped[int | None] = mapped_column(nullable=True)
    fecha_entrega_estimada: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    tienda: Mapped["Tienda"] = relationship("Tienda", back_populates="ordenes")
    proveedor: Mapped["Proveedor"] = relationship(
        "Proveedor", back_populates="ordenes"
    )
    agrupacion: Mapped["Agrupacion | None"] = relationship(
        "Agrupacion", back_populates="ordenes"
    )
    historial: Mapped[list["HistorialTracking"]] = relationship(
        "HistorialTracking",
        back_populates="orden",
        order_by="HistorialTracking.fecha_registro",
        cascade="all, delete-orphan",
    )
