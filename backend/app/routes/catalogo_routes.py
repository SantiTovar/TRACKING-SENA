"""Rutas de catálogos auxiliares."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.tracking import (
    ConfigTransitoOut,
    ConfigTransitoUpdate,
    ProveedorCreate,
    ProveedorOut,
    ProveedorUpdate,
    TiendaCreate,
    TiendaOut,
    TiendaUpdate,
)
from app.security import get_current_user, require_admin
from app.services.catalogo_service import CatalogoService

router = APIRouter(
    prefix="/api/catalogos",
    tags=["Catálogos"],
    dependencies=[Depends(get_current_user)],
)

# Las rutas que crean, modifican o eliminan exigen además rol administrador.
SOLO_ADMIN = [Depends(require_admin)]


@router.get("/tiendas", response_model=list[TiendaOut])
def listar_tiendas(
    q: str | None = Query(None, description="Buscar por código, nombre o ciudad"),
    db: Session = Depends(get_db),
):
    """Lista las tiendas activas, con búsqueda opcional por texto."""
    return CatalogoService(db).listar_tiendas(q)


@router.post("/tiendas", response_model=TiendaOut, status_code=201, dependencies=SOLO_ADMIN)
def crear_tienda(datos: TiendaCreate, db: Session = Depends(get_db)):
    """Registra una nueva tienda destino."""
    return CatalogoService(db).crear_tienda(datos)


@router.get("/tiendas/{tienda_id}", response_model=TiendaOut)
def obtener_tienda(tienda_id: int, db: Session = Depends(get_db)):
    """Consulta una tienda por su id (404 si no existe o está eliminada)."""
    return CatalogoService(db).obtener_tienda(tienda_id)


@router.put("/tiendas/{tienda_id}", response_model=TiendaOut, dependencies=SOLO_ADMIN)
def actualizar_tienda(tienda_id: int, datos: TiendaUpdate, db: Session = Depends(get_db)):
    """Actualiza nombre, ciudad o dirección de una tienda."""
    return CatalogoService(db).actualizar_tienda(tienda_id, datos)


@router.delete("/tiendas/{tienda_id}", status_code=204, dependencies=SOLO_ADMIN)
def eliminar_tienda(tienda_id: int, db: Session = Depends(get_db)):
    """Elimina lógicamente una tienda (deja de aparecer en el listado)."""
    CatalogoService(db).eliminar_tienda(tienda_id)


@router.get("/proveedores", response_model=list[ProveedorOut])
def listar_proveedores(
    q: str | None = Query(None, description="Buscar por código, nombre o país"),
    db: Session = Depends(get_db),
):
    """Lista los proveedores activos, con búsqueda opcional por texto."""
    return CatalogoService(db).listar_proveedores(q)


@router.post("/proveedores", response_model=ProveedorOut, status_code=201, dependencies=SOLO_ADMIN)
def crear_proveedor(datos: ProveedorCreate, db: Session = Depends(get_db)):
    """Registra un nuevo proveedor."""
    return CatalogoService(db).crear_proveedor(datos)


@router.get("/proveedores/{proveedor_id}", response_model=ProveedorOut)
def obtener_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    """Consulta un proveedor por su id (404 si no existe o está eliminado)."""
    return CatalogoService(db).obtener_proveedor(proveedor_id)


@router.put("/proveedores/{proveedor_id}", response_model=ProveedorOut, dependencies=SOLO_ADMIN)
def actualizar_proveedor(proveedor_id: int, datos: ProveedorUpdate, db: Session = Depends(get_db)):
    """Actualiza nombre o país de un proveedor."""
    return CatalogoService(db).actualizar_proveedor(proveedor_id, datos)


@router.delete("/proveedores/{proveedor_id}", status_code=204, dependencies=SOLO_ADMIN)
def eliminar_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    """Elimina lógicamente un proveedor (deja de aparecer en el listado)."""
    CatalogoService(db).eliminar_proveedor(proveedor_id)


@router.get("/config-transito", response_model=list[ConfigTransitoOut])
def listar_config_transito(db: Session = Depends(get_db)):
    """Devuelve los días estimados configurados para cada hito logístico."""
    return CatalogoService(db).listar_config_transito()


@router.patch("/config-transito", response_model=list[ConfigTransitoOut], dependencies=SOLO_ADMIN)
def actualizar_config_transito(
    items: list[ConfigTransitoUpdate],
    db: Session = Depends(get_db),
):
    """Actualiza los días estimados de tránsito de uno o varios hitos."""
    return CatalogoService(db).actualizar_config_transito(items)
