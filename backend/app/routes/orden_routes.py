"""Rutas REST para órdenes de compra."""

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
from app.security import get_current_user
from app.services.tracking_service import TrackingService

router = APIRouter(prefix="/api/ordenes", tags=["Órdenes de Compra"])


@router.get("/estados", response_model=list[EstadoLogisticoOut])
def listar_estados():
    """Catálogo de hitos logísticos en orden secuencial."""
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
    return TrackingService(db).listar_ordenes()


@router.post("", response_model=OrdenCompraOut, status_code=201)
def crear_orden(
    datos: OrdenCompraCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    return TrackingService(db).crear_orden(datos, usuario=usuario.username)


@router.post("/escaneo", response_model=EscaneoResponse)
def registrar_escaneo(
    body: EscaneoRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Actualiza tracking al leer el código de barras de la OC en un punto logístico."""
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
    return TrackingService(db).obtener_orden_por_id(orden_id)


@router.get("/numero/{numero_oc}", response_model=OrdenCompraOut)
def obtener_por_numero(
    numero_oc: str,
    db: Session = Depends(get_db),
    _usuario: Usuario = Depends(get_current_user),
):
    return TrackingService(db).obtener_orden_por_numero(numero_oc)


@router.get("/numero/{numero_oc}/timeline", response_model=TrackingTimelineOut)
def obtener_timeline(numero_oc: str, db: Session = Depends(get_db)):
    """Consulta pública: no requiere sesión (es el tracking de cara al cliente)."""
    return TrackingService(db).obtener_timeline(numero_oc)


@router.patch("/{orden_id}/avanzar", response_model=OrdenCompraOut)
def avanzar_estado(
    orden_id: int,
    body: EstadoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    # El autor del hito es siempre el usuario de la sesión, nunca un valor
    # enviado por el cliente: así el historial sirve como auditoría real.
    return TrackingService(db).avanzar_estado(
        orden_id,
        observaciones=body.observaciones,
        usuario=usuario.username,
    )
