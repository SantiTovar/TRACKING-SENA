"""Esquemas del cuadro general / dashboard."""

from datetime import date

from pydantic import BaseModel, Field


class AgrupacionCreate(BaseModel):
    codigo: str = Field(..., min_length=2, max_length=30)
    nombre: str = Field(..., min_length=2, max_length=150)
    descripcion: str | None = None


class AgrupacionOut(BaseModel):
    id: int
    codigo: str
    nombre: str
    descripcion: str | None = None

    model_config = {"from_attributes": True}


class OrdenDashboardOut(BaseModel):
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
    semaforo: str = "proceso"  # entregado | retrasado | riesgo | proceso
    progreso: int = 0  # % de avance en el flujo de hitos


class AgrupacionResumenOut(BaseModel):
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
    total_ordenes: int
    total_agrupaciones: int
    total_tiendas_destino: int
    total_unidades: int
    valor_declarado_total: float
    ordenes_en_transito: int
    por_estado: list[dict]
    agrupaciones: list[AgrupacionResumenOut]


class CargaMasivaResultado(BaseModel):
    creadas: int
    errores: list[str]
    agrupacion: str | None = None
