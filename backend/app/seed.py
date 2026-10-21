"""Datos iniciales para desarrollo."""

import logging

from sqlalchemy.orm import Session

from app.config import ESTADOS_LOGISTICOS, settings
from app.models.estado_logistico import EstadoLogistico
from app.models.proveedor import Proveedor
from app.models.tienda import Tienda
from app.models.usuario import Usuario
from app.security import hash_password

logger = logging.getLogger("tracking_sena")


def seed_estados_logisticos(db: Session) -> None:
    """Sincroniza la tabla estado_logistico con app.config.ESTADOS_LOGISTICOS.

    Debe ejecutarse antes de sembrar/crear cualquier orden_compra, ya que
    orden_compra.estado_actual y historial_tracking.estado tienen FK hacia
    esta tabla.
    """
    existentes = {e.codigo: e for e in db.query(EstadoLogistico).all()}
    for estado in ESTADOS_LOGISTICOS:
        registro = existentes.get(estado["codigo"])
        if registro is None:
            db.add(
                EstadoLogistico(
                    codigo=estado["codigo"],
                    nombre=estado["nombre"],
                    orden_secuencial=estado["orden"],
                    descripcion=estado.get("descripcion"),
                )
            )
        else:
            # config.py es la fuente de verdad: se actualizan nombre y descripción
            # si cambiaron (p. ej. TRANSPORTE_FINAL al agregarse ENTREGADO).
            registro.nombre = estado["nombre"]
            registro.descripcion = estado.get("descripcion")
    db.commit()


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


def seed_admin_user(db: Session) -> None:
    """Crea el usuario administrador inicial si todavía no existe ninguna cuenta."""
    if db.query(Usuario).count() > 0:
        return

    db.add(
        Usuario(
            username=settings.admin_username,
            nombre_completo=settings.admin_nombre,
            password_hash=hash_password(settings.admin_password),
        )
    )
    db.commit()
    logger.warning(
        "Usuario administrador sembrado (username=%s). "
        "Cambia la contraseña por defecto antes de exponer la app.",
        settings.admin_username,
    )
