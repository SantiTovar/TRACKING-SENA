"""Esquemas Pydantic para validación y respuestas de la API."""

import re
from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.config import hoy

# Formato permitido para número de OC (letras, números y guiones)
PATRON_NUMERO_OC = re.compile(r"^[A-Za-z0-9]+(-[A-Za-z0-9]+)*$")

# Límites de negocio para los campos numéricos.
MAX_UNIDADES = 1_000_000
MAX_VALOR_DECLARADO = 999_999_999_999.99  # cabe en NUMERIC(14, 2)
MAX_OBSERVACIONES = 500


def validar_numero_oc(valor: str) -> str:
    """Quita espacios en los extremos y verifica el formato del número de OC.

    Raises:
        ValueError: si contiene caracteres distintos de letras, números y
            guiones, o si empieza o termina en guion.
    """
    limpio = valor.strip()
    if not PATRON_NUMERO_OC.fullmatch(limpio):
        raise ValueError(
            "solo se permiten letras, números y guiones (ej. OC-2026-001), "
            "sin espacios ni caracteres especiales"
        )
    return limpio


class TiendaOut(BaseModel):
    """Tienda destino tal como la devuelve la API."""

    id: int
    codigo: str
    nombre: str
    ciudad: str
    direccion: str | None = None

    model_config = {"from_attributes": True}


class ProveedorOut(BaseModel):
    """Proveedor de origen tal como lo devuelve la API."""

    id: int
    codigo: str
    nombre: str
    pais: str

    model_config = {"from_attributes": True}


class TiendaCreate(BaseModel):
    """Datos de entrada para crear una tienda (longitudes validadas)."""

    codigo: str = Field(..., min_length=2, max_length=20)
    nombre: str = Field(..., min_length=2, max_length=150)
    ciudad: str = Field(..., min_length=2, max_length=100)
    direccion: str | None = None


class TiendaUpdate(BaseModel):
    """Campos opcionales: solo se actualiza lo que el cliente envíe."""

    nombre: str | None = Field(None, min_length=2, max_length=150)
    ciudad: str | None = Field(None, min_length=2, max_length=100)
    direccion: str | None = None


class ProveedorCreate(BaseModel):
    """Datos de entrada para crear un proveedor (longitudes validadas)."""

    codigo: str = Field(..., min_length=2, max_length=20)
    nombre: str = Field(..., min_length=2, max_length=150)
    pais: str = Field(..., min_length=2, max_length=100)


class ProveedorUpdate(BaseModel):
    """Campos opcionales: solo se modifican los que el cliente envía (el código no cambia)."""

    nombre: str | None = Field(None, min_length=2, max_length=150)
    pais: str | None = Field(None, min_length=2, max_length=100)


class ConfigTransitoOut(BaseModel):
    """Días estimados configurados para un hito logístico."""

    estado_codigo: str
    nombre_estado: str
    dias_estimados: int


class ConfigTransitoUpdate(BaseModel):
    """Cambio de días estimados de un hito (entre 0 y 365)."""

    estado_codigo: str
    dias_estimados: int = Field(..., ge=0, le=365)


class EscaneoRequest(BaseModel):
    """Lectura del código de barras de una OC en un punto logístico."""

    numero_oc: str = Field(..., min_length=3, max_length=30)
    punto_escaneo: str = Field("CEDI", min_length=2, max_length=50)
    observaciones: str | None = Field(None, max_length=MAX_OBSERVACIONES)

    # Misma regla de formato que al crear la OC.
    _validar_numero = field_validator("numero_oc")(validar_numero_oc)


class EscaneoResponse(BaseModel):
    """Resultado del escaneo: estado anterior, nuevo estado y mensaje."""

    numero_oc: str
    estado_anterior: str
    estado_actual: str
    nombre_estado_actual: str
    mensaje: str


class OrdenCompraCreate(BaseModel):
    """Datos de entrada para registrar una OC.

    Validaciones:
        * numero_oc: 3 a 30 caracteres; solo letras, números y guiones.
        * fecha_creacion: fecha válida y no futura (si no llega, se usa hoy).
        * tienda_id / proveedor_id: enteros positivos.
        * unidades: entero entre 0 y 1.000.000.
        * valor_declarado: número entre 0 y 999.999.999.999,99.
        * tipo_mercancia: máximo 150 caracteres; observaciones: máximo 500.
    """

    numero_oc: str = Field(..., min_length=3, max_length=30)
    fecha_creacion: date | None = None
    tienda_id: int = Field(..., gt=0)
    proveedor_id: int = Field(..., gt=0)
    agrupacion_id: int | None = Field(None, gt=0)
    unidades: int | None = Field(None, ge=0, le=MAX_UNIDADES)
    tipo_mercancia: str | None = Field(None, max_length=150)
    valor_declarado: float | None = Field(None, ge=0, le=MAX_VALOR_DECLARADO)
    observaciones: str | None = Field(None, max_length=MAX_OBSERVACIONES)

    _validar_numero = field_validator("numero_oc")(validar_numero_oc)

    @field_validator("fecha_creacion")
    @classmethod
    def validar_fecha_no_futura(cls, valor: date | None) -> date | None:
        """Una OC no puede registrarse con una fecha posterior a hoy."""
        if valor is not None and valor > hoy():
            raise ValueError("la fecha de la OC no puede ser posterior a hoy")
        return valor


class EstadoUpdate(BaseModel):
    """Datos opcionales al avanzar manualmente el estado de una OC.

    El autor del avance no se recibe aquí: se toma de la sesión, para que el
    historial no se pueda falsificar desde el navegador.
    """

    observaciones: str | None = Field(None, max_length=MAX_OBSERVACIONES)


class HistorialOut(BaseModel):
    """Registro del historial: hito alcanzado, fecha, usuario y nota."""

    id: int
    estado: str
    nombre_estado: str
    fecha_registro: datetime
    observaciones: str | None = None
    usuario: str | None = None

    model_config = {"from_attributes": True}


class AgrupacionBrief(BaseModel):
    """Datos mínimos de la agrupación a la que pertenece una OC."""

    id: int
    codigo: str
    nombre: str

    model_config = {"from_attributes": True}


class OrdenCompraOut(BaseModel):
    """Detalle completo de una OC, con tienda, proveedor e historial."""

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
    # Calculados en el backend (app/services/semaforo.py).
    urgencia: str = "calma"  # entregada | vencida | urgente | proxima | calma
    dias_restantes: int | None = None  # negativo si la fecha estimada ya pasó
    progreso: int = 0  # porcentaje de avance en el flujo de hitos

    model_config = {"from_attributes": True}


class OrdenResumenOut(BaseModel):
    """Fila resumida de una OC para el listado del panel."""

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
    # Datos extra para el cuadro general (bandeja de pendientes).
    tienda_codigo: str | None = None
    tienda_ciudad: str | None = None
    proveedor_pais: str | None = None
    ultima_observacion: str | None = None
    # Calculados en el backend (app/services/semaforo.py).
    urgencia: str = "calma"  # entregada | vencida | urgente | proxima | calma
    dias_restantes: int | None = None  # negativo si la fecha estimada ya pasó
    progreso: int = 0  # porcentaje de avance en el flujo de hitos

    model_config = {"from_attributes": True}


class EstadoLogisticoOut(BaseModel):
    """Hito del catálogo de estados logísticos."""

    codigo: str
    nombre: str
    orden: int
    icono: str


class TrackingTimelineOut(BaseModel):
    """Línea de tiempo pública de la OC con el estado visual de cada hito."""

    numero_oc: str
    estado_actual: str
    nombre_estado_actual: str
    tienda: TiendaOut
    proveedor: ProveedorOut
    fecha_creacion: date
    dias_transito_estimado: int | None = None
    fecha_entrega_estimada: date | None = None
    # Calculados en el backend (app/services/semaforo.py).
    urgencia: str = "calma"  # entregada | vencida | urgente | proxima | calma
    dias_restantes: int | None = None  # negativo si la fecha estimada ya pasó
    progreso: int = 0  # porcentaje de avance en el flujo de hitos
    hitos: list[dict]
    historial: list[HistorialOut]
