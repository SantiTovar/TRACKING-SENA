"""Rutas de catálogos auxiliares."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.tracking import (
    ConfigTransitoOut,
    ConfigTransitoUpdate,
    ProveedorCreate,
    ProveedorOut,
    TiendaCreate,
    TiendaOut,
)
from app.security import get_current_user
from app.services.catalogo_service import CatalogoService

router = APIRouter(
    prefix="/api/catalogos",
    tags=["Catálogos"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/tiendas", response_model=list[TiendaOut])
def listar_tiendas(
    q: str | None = Query(None, description="Buscar por código, nombre o ciudad"),
    db: Session = Depends(get_db),
):
    """Lista las tiendas activas, con búsqueda opcional por texto."""
    return CatalogoService(db).listar_tiendas(q)


@router.post("/tiendas", response_model=TiendaOut, status_code=201)
def crear_tienda(datos: TiendaCreate, db: Session = Depends(get_db)):
    """Registra una nueva tienda destino."""
    return CatalogoService(db).crear_tienda(datos)


@router.get("/proveedores", response_model=list[ProveedorOut])
def listar_proveedores(
    q: str | None = Query(None, description="Buscar por código, nombre o país"),
    db: Session = Depends(get_db),
):
    """Lista los proveedores activos, con búsqueda opcional por texto."""
    return CatalogoService(db).listar_proveedores(q)


@router.post("/proveedores", response_model=ProveedorOut, status_code=201)
def crear_proveedor(datos: ProveedorCreate, db: Session = Depends(get_db)):
    """Registra un nuevo proveedor."""
    return CatalogoService(db).crear_proveedor(datos)


@router.get("/config-transito", response_model=list[ConfigTransitoOut])
def listar_config_transito(db: Session = Depends(get_db)):
    """Devuelve los días estimados configurados para cada hito logístico."""
    return CatalogoService(db).listar_config_transito()


@router.patch("/config-transito", response_model=list[ConfigTransitoOut])
def actualizar_config_transito(
    items: list[ConfigTransitoUpdate],
    db: Session = Depends(get_db),
):
    """Actualiza los días estimados de tránsito de uno o varios hitos."""
    return CatalogoService(db).actualizar_config_transito(items)
