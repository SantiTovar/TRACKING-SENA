"""Cálculo de tiempos de tránsito estimados."""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.config import ESTADOS_LOGISTICOS
from app.models.config_transito import ConfigTransito
from app.models.proveedor import Proveedor

DEFAULT_DIAS: dict[str, int] = {
    "CREACION": 1,
    "CEDI_ORIGEN": 3,
    "TRANSPORTE_INTERNACIONAL": 14,
    "TRANSPORTE_CEDI_NACIONAL": 5,
    "PROCESAMIENTO_CEDI": 4,
    "TRANSPORTE_FINAL": 2,
}

PAIS_LOCAL = "Colombia"
DIAS_EXTRA_INTERNACIONAL = 7


def seed_config_transito(db: Session) -> None:
    """Crea la configuración por defecto de los hitos que todavía no la tienen.

    No toca los días que el administrador ya ajustó; solo completa los hitos
    que se agreguen al catálogo después de creada la base.
    """
    existentes = {c.estado_codigo for c in db.query(ConfigTransito).all()}
    faltantes = [e for e in ESTADOS_LOGISTICOS if e["codigo"] not in existentes]
    for estado in faltantes:
        db.add(
            ConfigTransito(
                estado_codigo=estado["codigo"],
                dias_estimados=DEFAULT_DIAS.get(estado["codigo"], 1),
            )
        )
    if faltantes:
        db.commit()


def obtener_dias_por_estado(db: Session) -> dict[str, int]:
    """Mapa estado → días desde BD o defaults."""
    configs = db.query(ConfigTransito).all()
    if not configs:
        return DEFAULT_DIAS.copy()
    return {c.estado_codigo: c.dias_estimados for c in configs}


def calcular_transito(
    db: Session,
    proveedor: Proveedor,
    fecha_creacion: date,
) -> tuple[int, date]:
    """Calcula los días totales y la fecha estimada de entrega en tienda.

    Suma los días configurados para cada hito y, si el proveedor no es de
    Colombia, agrega los días extra de tránsito internacional.

    Returns:
        Tupla (días totales, fecha estimada de entrega).
    """
    dias_map = obtener_dias_por_estado(db)
    total = sum(
        dias_map.get(e["codigo"], DEFAULT_DIAS.get(e["codigo"], 1))
        for e in ESTADOS_LOGISTICOS
    )

    if proveedor.pais.strip().lower() != PAIS_LOCAL.lower():
        total += DIAS_EXTRA_INTERNACIONAL

    fecha_entrega = fecha_creacion + timedelta(days=total)
    return total, fecha_entrega
