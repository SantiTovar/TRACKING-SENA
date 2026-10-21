"""Reglas de semáforo de entrega y porcentaje de avance de una OC.

Vive en el backend (y no en cada pantalla) para que el panel admin, el cuadro
general y el tracking público muestren exactamente el mismo resultado.
"""

from datetime import date

from app.config import CODIGOS_ESTADO
from app.config import hoy as hoy_negocio

ESTADO_FINAL = CODIGOS_ESTADO[-1]
DIAS_UMBRAL_RIESGO = 2


def calcular_semaforo(
    estado_actual: str,
    fecha_entrega_estimada: date | None,
    hoy: date | None = None,
) -> str:
    """Devuelve 'entregado', 'retrasado', 'riesgo' o 'proceso'."""
    if estado_actual == ESTADO_FINAL:
        return "entregado"
    if fecha_entrega_estimada:
        dias_restantes = (fecha_entrega_estimada - (hoy or hoy_negocio())).days
        if dias_restantes < 0:
            return "retrasado"
        if dias_restantes <= DIAS_UMBRAL_RIESGO:
            return "riesgo"
    return "proceso"


def porcentaje_avance(estado_actual: str) -> int:
    """0 % recién creada, 100 % en el último hito, proporcional en medio."""
    if estado_actual not in CODIGOS_ESTADO:
        return 0
    return round(CODIGOS_ESTADO.index(estado_actual) * 100 / (len(CODIGOS_ESTADO) - 1))
