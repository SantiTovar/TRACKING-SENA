"""Configuración central de la aplicación."""

from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Variables de entorno y constantes de negocio."""

    database_url: str = (
        "postgresql://trackoc_app:cambiar@localhost:5432/tracking_sena"
    )
    # Base exclusiva para pytest; nunca debe ser la misma que database_url.
    test_database_url: str | None = None
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = False
    # Zona horaria del negocio: define qué día es "hoy" para fechas de OC y
    # semáforo. Necesaria porque el servidor en la nube corre en UTC.
    app_timezone: str = "America/Bogota"

    # Autenticación
    secret_key: str = "inseguro-cambiar-en-.env-CHANGE-ME"
    access_token_expire_minutes: int = 480  # 8 horas (una jornada laboral)
    cookie_secure: bool = False  # True solo si la app corre detrás de HTTPS

    # Usuario administrador sembrado al primer arranque (si no hay ninguno)
    admin_username: str = "admin"
    admin_password: str = "cambiar123"
    admin_nombre: str = "Administrador"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
    )


settings = Settings()

# Secuencia estricta de estados logísticos (7 hitos; el último, ENTREGADO, cierra la OC)
ESTADOS_LOGISTICOS: list[dict] = [
    {
        "codigo": "CREACION",
        "nombre": "Creación de OC",
        "orden": 1,
        "icono": "bi-file-earmark-plus",
        "descripcion": "Registro inicial de la orden de compra",
    },
    {
        "codigo": "CEDI_ORIGEN",
        "nombre": "Proceso en CEDI Origen",
        "orden": 2,
        "icono": "bi-box-seam",
        "descripcion": "Recepción, preparación y despacho del proveedor",
    },
    {
        "codigo": "TRANSPORTE_INTERNACIONAL",
        "nombre": "Transporte Internacional",
        "orden": 3,
        "icono": "bi-airplane",
        "descripcion": "Tránsito hacia el país de destino",
    },
    {
        "codigo": "TRANSPORTE_CEDI_NACIONAL",
        "nombre": "Transporte a CEDI Nacional",
        "orden": 4,
        "icono": "bi-truck",
        "descripcion": "Aduana/puerto y traslado al CEDI principal",
    },
    {
        "codigo": "PROCESAMIENTO_CEDI",
        "nombre": "Procesamiento CEDI Nacional",
        "orden": 5,
        "icono": "bi-building-gear",
        "descripcion": "Recepción, procesamiento y preparación de salida",
    },
    {
        "codigo": "TRANSPORTE_FINAL",
        "nombre": "Transporte Final (Última Milla)",
        "orden": 6,
        "icono": "bi-truck-front",
        "descripcion": "Tránsito de última milla hacia la tienda destino",
    },
    {
        "codigo": "ENTREGADO",
        "nombre": "Entregado en Tienda",
        "orden": 7,
        "icono": "bi-shop",
        "descripcion": "Recepción confirmada en la tienda física destino",
    },
]

CODIGOS_ESTADO = [e["codigo"] for e in ESTADOS_LOGISTICOS]


def hoy() -> date:
    """Fecha actual en la zona horaria del negocio (no la del servidor)."""
    return datetime.now(ZoneInfo(settings.app_timezone)).date()

_NOMBRES_ESTADO = {e["codigo"]: e["nombre"] for e in ESTADOS_LOGISTICOS}


def nombre_estado(codigo: str) -> str:
    """Nombre legible de un estado logístico (o el código si no existe)."""
    return _NOMBRES_ESTADO.get(codigo, codigo)
