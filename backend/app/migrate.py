"""Migraciones básicas para agregar columnas faltantes."""

import logging

from sqlalchemy import inspect, text

from app import database

logger = logging.getLogger("tracking_sena")


def _add_column_if_missing(table: str, column: str, ddl: str) -> list[str]:
    """Devuelve el ALTER TABLE a ejecutar si la columna no existe en la tabla."""
    inspector = inspect(database.engine)
    if table not in inspector.get_table_names():
        return []
    columnas = {c["name"] for c in inspector.get_columns(table)}
    if column not in columnas:
        return [ddl]
    return []


def run_migrations() -> None:
    """Agrega las columnas nuevas que falten en bases ya existentes (orden_compra y usuario)."""
    alteraciones = []
    alteraciones += _add_column_if_missing(
        "orden_compra",
        "fecha_entrega_estimada",
        "ALTER TABLE orden_compra ADD COLUMN fecha_entrega_estimada DATE",
    )
    alteraciones += _add_column_if_missing(
        "orden_compra",
        "dias_transito_estimado",
        "ALTER TABLE orden_compra ADD COLUMN dias_transito_estimado INTEGER",
    )
    alteraciones += _add_column_if_missing(
        "orden_compra",
        "agrupacion_id",
        "ALTER TABLE orden_compra ADD COLUMN agrupacion_id INTEGER",
    )
    alteraciones += _add_column_if_missing(
        "orden_compra",
        "unidades",
        "ALTER TABLE orden_compra ADD COLUMN unidades INTEGER DEFAULT 0",
    )
    alteraciones += _add_column_if_missing(
        "orden_compra",
        "tipo_mercancia",
        "ALTER TABLE orden_compra ADD COLUMN tipo_mercancia VARCHAR(150)",
    )
    alteraciones += _add_column_if_missing(
        "orden_compra",
        "valor_declarado",
        "ALTER TABLE orden_compra ADD COLUMN valor_declarado NUMERIC(14,2)",
    )

    alteraciones += _add_column_if_missing(
        "usuario",
        "rol",
        "ALTER TABLE usuario ADD COLUMN rol VARCHAR(20) NOT NULL DEFAULT 'administrador'",
    )

    if not alteraciones:
        return

    with database.engine.begin() as conn:
        for sql in alteraciones:
            try:
                conn.execute(text(sql))
            except Exception:
                logger.exception("Fallo al ejecutar migración: %s", sql)
