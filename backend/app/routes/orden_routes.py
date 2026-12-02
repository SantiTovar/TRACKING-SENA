"""Controlador REST del módulo de Órdenes de Compra (OC).

Expone los endpoints ``/api/ordenes``. Cada ruta valida la entrada con los
esquemas Pydantic, exige sesión para consultar (``get_current_user``) y rol
administrador para modificar (``require_admin``), y delega la lógica de negocio
en ``TrackingService``. El autor que queda en el historial es siempre el usuario
de la sesión, nunca un valor enviado por el cliente.

Métodos HTTP usados:
    * GET    -> consultar (listar, detalle, línea de tiempo).
    * POST   -> crear una OC o registrar un escaneo.
    * PATCH  -> avanzar parcialmente el estado de una OC existente.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import ESTADOS_LOGISTICOS
from app.database import get_db
from app.models.usuario import Usuario
from app.schemas.tracking import (
    EscaneoRequest,
    EscaneoResponse,
    EstadoLogisticoOut,
    EstadoUpdate,
    OrdenCompraCreate,
    OrdenCompraOut,
    OrdenResumenOut,
    TrackingTimelineOut,
)
from app.security import get_current_user, require_admin
from app.services.tracking_service import TrackingService

router = APIRouter(prefix="/api/ordenes", tags=["Órdenes de Compra"])


@router.get("/estados", response_model=list[EstadoLogisticoOut])
def listar_estados():
    """Devuelve el catálogo de los hitos logísticos en orden secuencial."""
    return [
        EstadoLogisticoOut(
            codigo=e["codigo"],
            nombre=e["nombre"],
            orden=e["orden"],
            icono=e["icono"],
        )
        for e in ESTADOS_LOGISTICOS
    ]


@router.get("", response_model=list[OrdenResumenOut])
def listar_ordenes(
    db: Session = Depends(get_db),
    _usuario: Usuario = Depends(get_current_user),
):
    """Lista todas las OC en formato resumen (requiere sesión)."""
    return TrackingService(db).listar_ordenes()


@router.post("", response_model=OrdenCompraOut, status_code=201)
def crear_orden(
    datos: OrdenCompraCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_admin),
):
    """Registra una nueva OC y responde 201 con su detalle (solo administrador)."""
    return TrackingService(db).crear_orden(datos, usuario=usuario.username)


@router.post("/escaneo", response_model=EscaneoResponse)
def registrar_escaneo(
    body: EscaneoRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_admin),
):
    """Avanza la OC al leer su código de barras en un punto logístico (solo administrador)."""
    return TrackingService(db).registrar_escaneo(
        body.numero_oc,
        punto_escaneo=body.punto_escaneo,
        observaciones=body.observaciones,
        usuario=usuario.username,
    )


@router.get("/{orden_id}", response_model=OrdenCompraOut)
def obtener_orden(
    orden_id: int,
    db: Session = Depends(get_db),
    _usuario: Usuario = Depends(get_current_user),
):
    """Devuelve el detalle de una OC por su id interno (requiere sesión)."""
    return TrackingService(db).obtener_orden_por_id(orden_id)


@router.get("/numero/{numero_oc}", response_model=OrdenCompraOut)
def obtener_por_numero(
    numero_oc: str,
    db: Session = Depends(get_db),
    _usuario: Usuario = Depends(get_current_user),
):
    """Devuelve el detalle de una OC por su número (requiere sesión)."""
    return TrackingService(db).obtener_orden_por_numero(numero_oc)


@router.get("/numero/{numero_oc}/timeline", response_model=TrackingTimelineOut)
def obtener_timeline(numero_oc: str, db: Session = Depends(get_db)):
    """Consulta pública de la línea de tiempo de una OC.

    No requiere sesión: es el tracking que consultan las tiendas o clientes
    desde ``tracking.html`` con el número de la orden.
    """
    return TrackingService(db).obtener_timeline(numero_oc)


@router.patch("/{orden_id}/avanzar", response_model=OrdenCompraOut)
def avanzar_estado(
    orden_id: int,
    body: EstadoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_admin),
):
    """Avanza manualmente la OC al siguiente hito desde el panel (solo administrador)."""
    return TrackingService(db).avanzar_estado(
        orden_id,
        observaciones=body.observaciones,
        usuario=usuario.username,
    )
