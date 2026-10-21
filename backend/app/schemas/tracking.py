"""Esquemas Pydantic para la API."""

from datetime import date, datetime

from pydantic import BaseModel, Field


class TiendaOut(BaseModel):
    id: int
    codigo: str
    nombre: str
    ciudad: str
    direccion: str | None = None

    model_config = {"from_attributes": True}


class ProveedorOut(BaseModel):
    id: int
    codigo: str
    nombre: str
    pais: str

    model_config = {"from_attributes": True}


class TiendaCreate(BaseModel):
    codigo: str = Field(..., min_length=2, max_length=20)
    nombre: str = Field(..., min_length=2, max_length=150)
    ciudad: str = Field(..., min_length=2, max_length=100)
    direccion: str | None = None


class ProveedorCreate(BaseModel):
    codigo: str = Field(..., min_length=2, max_length=20)
    nombre: str = Field(..., min_length=2, max_length=150)
    pais: str = Field(..., min_length=2, max_length=100)


class ConfigTransitoOut(BaseModel):
    estado_codigo: str
    nombre_estado: str
    dias_estimados: int


class ConfigTransitoUpdate(BaseModel):
    estado_codigo: str
    dias_estimados: int = Field(..., ge=0, le=365)


class EscaneoRequest(BaseModel):
    numero_oc: str = Field(..., min_length=3, max_length=30)
    punto_escaneo: str = "CEDI"
    observaciones: str | None = None


class EscaneoResponse(BaseModel):
    numero_oc: str
    estado_anterior: str
    estado_actual: str
    nombre_estado_actual: str
    mensaje: str


class OrdenCompraCreate(BaseModel):
    numero_oc: str = Field(..., min_length=3, max_length=30)
    fecha_creacion: date | None = None
    tienda_id: int
    proveedor_id: int
    agrupacion_id: int | None = None
    unidades: int | None = Field(None, ge=0)
    tipo_mercancia: str | None = Field(None, max_length=150)
    valor_declarado: float | None = Field(None, ge=0)
    observaciones: str | None = None


class EstadoUpdate(BaseModel):
    observaciones: str | None = None


class HistorialOut(BaseModel):
    id: int
    estado: str
    nombre_estado: str
    fecha_registro: datetime
    observaciones: str | None = None
    usuario: str | None = None

    model_config = {"from_attributes": True}


class AgrupacionBrief(BaseModel):
    id: int
    codigo: str
    nombre: str

    model_config = {"from_attributes": True}


class OrdenCompraOut(BaseModel):
    id: int
    numero_oc: str
    fecha_creacion: date
    estado_actual: str
    nombre_estado_actual: str
    unidades: int | None = None
    tipo_mercancia: str | None = None
    valor_declarado: float | None = None
    dias_transito_estimado: int | None = None
    fecha_entrega_estimada: date | None = None
    tienda: TiendaOut
    proveedor: ProveedorOut
    agrupacion: AgrupacionBrief | None = None
    historial: list[HistorialOut] = []

    model_config = {"from_attributes": True}


class OrdenResumenOut(BaseModel):
    id: int
    numero_oc: str
    fecha_creacion: date
    estado_actual: str
    nombre_estado_actual: str
    tienda_nombre: str
    proveedor_nombre: str
    unidades: int | None = None
    tipo_mercancia: str | None = None
    valor_declarado: float | None = None
    agrupacion_codigo: str | None = None
    dias_transito_estimado: int | None = None
    fecha_entrega_estimada: date | None = None
    semaforo: str = "proceso"  # entregado | retrasado | riesgo | proceso
    progreso: int = 0  # % de avance en el flujo de hitos

    model_config = {"from_attributes": True}


class EstadoLogisticoOut(BaseModel):
    codigo: str
    nombre: str
    orden: int
    icono: str


class TrackingTimelineOut(BaseModel):
    numero_oc: str
    estado_actual: str
    nombre_estado_actual: str
    tienda: TiendaOut
    proveedor: ProveedorOut
    fecha_creacion: date
    dias_transito_estimado: int | None = None
    fecha_entrega_estimada: date | None = None
    semaforo: str = "proceso"  # entregado | retrasado | riesgo | proceso
    progreso: int = 0  # % de avance en el flujo de hitos
    hitos: list[dict]
    historial: list[HistorialOut]
