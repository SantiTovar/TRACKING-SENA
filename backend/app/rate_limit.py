"""Control de intentos de inicio de sesión en memoria."""

import time
from collections import defaultdict
from threading import Lock

MAX_INTENTOS = 5
VENTANA_SEGUNDOS = 15 * 60  # 15 minutos

_intentos_fallidos: dict[str, list[float]] = defaultdict(list)
_lock = Lock()


def _recientes(clave: str, ahora: float) -> list[float]:
    return [t for t in _intentos_fallidos[clave] if ahora - t < VENTANA_SEGUNDOS]


def excede_limite(clave: str) -> bool:
    ahora = time.time()
    with _lock:
        recientes = _recientes(clave, ahora)
        _intentos_fallidos[clave] = recientes
        return len(recientes) >= MAX_INTENTOS


def registrar_intento_fallido(clave: str) -> None:
    ahora = time.time()
    with _lock:
        _intentos_fallidos[clave] = _recientes(clave, ahora) + [ahora]


def limpiar_intentos(clave: str) -> None:
    with _lock:
        _intentos_fallidos.pop(clave, None)


def resetear_todo() -> None:
    """Limpia el registro de intentos (usado en pruebas)."""
    with _lock:
        _intentos_fallidos.clear()
