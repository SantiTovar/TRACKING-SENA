"""Urgencia de entrega y porcentaje de avance de una OC.

La regla vive en el backend (y no en cada pantalla) para que el cuadro general,
el panel administrador y la consulta pública muestren siempre lo mismo. El
frontend (``js/urgencia.js``) solo traduce el nivel a texto y color.

Escala de urgencia, con un solo significado en toda la aplicación:

* ``entregada``: la OC llegó al último hito (Transporte Final).
* ``vencida``: la fecha estimada de entrega ya pasó.
* ``urgente``: vence hoy, mañana o en 2 días.
* ``proxima``: vence en 3 a 5 días.
* ``calma``: faltan más de 5 días, o la OC no tiene fecha estimada.
"""

from datetime import date

from app.config import CODIGOS_ESTADO, ESTADO_FINAL
from app.config import hoy as hoy_negocio

DIAS_URGENTE = 2
DIAS_PROXIMA = 5


def dias_restantes(fecha_entrega: date | None, hoy: date | None = None) -> int | None:
    """Días que faltan para la entrega estimada (negativo si ya pasó).

    ``hoy`` se puede inyectar en las pruebas; si no llega, se usa la fecha
    actual en la zona horaria del negocio.
    """
    if fecha_entrega is None:
        return None
    return (fecha_entrega - (hoy or hoy_negocio())).days


def calcular_urgencia(
    estado_actual: str,
    fecha_entrega: date | None,
    hoy: date | None = None,
) -> str:
    """Devuelve el nivel de urgencia de una OC según la escala del módulo."""
    if estado_actual == ESTADO_FINAL:
        return "entregada"
    dias = dias_restantes(fecha_entrega, hoy)
    if dias is None:
        return "calma"
    if dias < 0:
        return "vencida"
    if dias <= DIAS_URGENTE:
        return "urgente"
    if dias <= DIAS_PROXIMA:
        return "proxima"
    return "calma"


def porcentaje_avance(estado_actual: str) -> int:
    """Porcentaje de avance: 0 recién creada, 100 en el último hito, proporcional en medio."""
    if estado_actual not in CODIGOS_ESTADO:
        return 0
    return round(CODIGOS_ESTADO.index(estado_actual) * 100 / (len(CODIGOS_ESTADO) - 1))
