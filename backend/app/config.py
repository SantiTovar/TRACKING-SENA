"""Configuración central de la aplicación."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Variables de entorno y constantes de negocio."""

    database_url: str = (
        "postgresql://postgres:postgres@localhost:5432/tracking_sena"
    )
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = False

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
    )


settings = Settings()

# Secuencia estricta de estados logísticos (6 hitos)
ESTADOS_LOGISTICOS: list[dict] = [
    {
        "codigo": "CREACION",
        "nombre": "Creación de OC",
        "orden": 1,
        "icono": "bi-file-earmark-plus",
    },
    {
        "codigo": "CEDI_ORIGEN",
        "nombre": "Proceso en CEDI Origen",
        "orden": 2,
        "icono": "bi-box-seam",
    },
    {
        "codigo": "TRANSPORTE_INTERNACIONAL",
        "nombre": "Transporte Internacional",
        "orden": 3,
        "icono": "bi-airplane",
    },
    {
        "codigo": "TRANSPORTE_CEDI_NACIONAL",
        "nombre": "Transporte a CEDI Nacional",
        "orden": 4,
        "icono": "bi-truck",
    },
    {
        "codigo": "PROCESAMIENTO_CEDI",
        "nombre": "Procesamiento CEDI Nacional",
        "orden": 5,
        "icono": "bi-building-gear",
    },
    {
        "codigo": "TRANSPORTE_FINAL",
        "nombre": "Transporte Final (Última Milla)",
        "orden": 6,
        "icono": "bi-shop",
    },
]

CODIGOS_ESTADO = [e["codigo"] for e in ESTADOS_LOGISTICOS]
