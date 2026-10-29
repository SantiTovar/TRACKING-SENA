"""Esquemas del cuadro general / dashboard."""

from datetime import date

from pydantic import BaseModel, Field


class AgrupacionCreate(BaseModel):
    """Datos de entrada para crear una agrupación."""

    codigo: str = Field(..., min_length=2, max_length=30)
    nombre: str = Field(..., min_length=2, max_length=150)
    descripcion: str | None = None


class AgrupacionOut(BaseModel):
    """Agrupación tal como la devuelve la API."""

    id: int
    codigo: str
    nombre: str
    descripcion: str | None = None

    model_config = {"from_attributes": True}


class OrdenDashboardOut(BaseModel):
    """Fila de orden de compra mostrada en el cuadro general."""

    numero_oc: str
    unidades: int | None = None
    tipo_mercancia: str | None = None
    valor_declarado: float | None = None
    tienda_nombre: str
    tienda_ciudad: str
    proveedor_nombre: str
    estado_actual: str
    nombre_estado_actual: str
    fecha_creacion: date | None = None
    fecha_entrega_estimada: date | None = None
    dias_transito_estimado: int | None = None


class AgrupacionResumenOut(BaseModel):
    """Totales de OC, unidades y valor por agrupación."""

    id: int
    codigo: str
    nombre: str
    total_ocs: int
    total_unidades: int
    valor_total: float
    tiendas_destino: list[str]
    tipos_mercancia: list[str]
    fecha_entrega_min: date | None = None
    fecha_entrega_max: date | None = None
    ordenes: list[OrdenDashboardOut] = []


class DashboardResumenOut(BaseModel):
    """Indicadores generales del cuadro de control."""

    total_ordenes: int
    total_agrupaciones: int
    total_tiendas_destino: int
    total_unidades: int
    valor_declarado_total: float
    ordenes_en_transito: int
    por_estado: list[dict]
    agrupaciones: list[AgrupacionResumenOut]


class CargaMasivaResultado(BaseModel):
    """Resultado de la carga masiva: órdenes creadas y errores por fila."""

    creadas: int
    errores: list[str]
    agrupacion: str | None = None
