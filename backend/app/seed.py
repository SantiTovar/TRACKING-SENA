"""Datos iniciales para desarrollo."""

from sqlalchemy.orm import Session

from app.models.proveedor import Proveedor
from app.models.tienda import Tienda


def seed_catalogos(db: Session) -> None:
    """Inserta tiendas y proveedores si las tablas están vacías."""
    if db.query(Tienda).count() == 0:
        db.add_all(
            [
                Tienda(
                    codigo="T001",
                    nombre="Tienda Centro Bogotá",
                    ciudad="Bogotá",
                    direccion="Calle 72 # 10-20",
                ),
                Tienda(
                    codigo="T002",
                    nombre="Tienda Medellín Norte",
                    ciudad="Medellín",
                    direccion="Av. El Poblado # 5-40",
                ),
                Tienda(
                    codigo="T003",
                    nombre="Tienda Cali Sur",
                    ciudad="Cali",
                    direccion="Carrera 100 # 15-30",
                ),
            ]
        )

    if db.query(Proveedor).count() == 0:
        db.add_all(
            [
                Proveedor(
                    codigo="P001",
                    nombre="Global Supply Co.",
                    pais="China",
                ),
                Proveedor(
                    codigo="P002",
                    nombre="Euro Logistics GmbH",
                    pais="Alemania",
                ),
                Proveedor(
                    codigo="P003",
                    nombre="Andes Trading S.A.",
                    pais="Colombia",
                ),
            ]
        )

    db.commit()
