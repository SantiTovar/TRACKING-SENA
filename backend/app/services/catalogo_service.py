"""CRUD de catálogos: tiendas, proveedores y tiempos de tránsito."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.config_transito import ConfigTransito
from app.models.proveedor import Proveedor
from app.models.tienda import Tienda
from app.schemas.tracking import (
    ConfigTransitoOut,
    ConfigTransitoUpdate,
    ProveedorCreate,
    ProveedorOut,
    TiendaCreate,
    TiendaOut,
)
from app.services.transito_service import seed_config_transito


class CatalogoService:
    """Gestión de catálogos desde el panel administrador."""

    def __init__(self, db: Session):
        """Recibe la sesión de base de datos de la petición."""
        self.db = db

    def listar_tiendas(self, q: str | None = None) -> list[TiendaOut]:
        """Lista tiendas activas filtrando por nombre, código o ciudad."""
        query = self.db.query(Tienda).filter(Tienda.activa.is_(True))
        if q:
            term = f"%{q.strip()}%"
            query = query.filter(
                (Tienda.nombre.ilike(term))
                | (Tienda.codigo.ilike(term))
                | (Tienda.ciudad.ilike(term))
            )
        tiendas = query.order_by(Tienda.nombre).limit(500).all()
        return [TiendaOut.model_validate(t) for t in tiendas]

    def crear_tienda(self, datos: TiendaCreate) -> TiendaOut:
        """Crea una tienda validando que el código no esté repetido."""
        if self.db.query(Tienda).filter_by(codigo=datos.codigo.upper()).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe tienda con código {datos.codigo}",
            )
        tienda = Tienda(
            codigo=datos.codigo.upper().strip(),
            nombre=datos.nombre.strip(),
            ciudad=datos.ciudad.strip(),
            direccion=datos.direccion,
        )
        self.db.add(tienda)
        self.db.commit()
        self.db.refresh(tienda)
        return TiendaOut.model_validate(tienda)

    def listar_proveedores(self, q: str | None = None) -> list[ProveedorOut]:
        """Lista proveedores activos filtrando por nombre, código o país."""
        query = self.db.query(Proveedor).filter(Proveedor.activo.is_(True))
        if q:
            term = f"%{q.strip()}%"
            query = query.filter(
                (Proveedor.nombre.ilike(term))
                | (Proveedor.codigo.ilike(term))
                | (Proveedor.pais.ilike(term))
            )
        proveedores = query.order_by(Proveedor.nombre).limit(500).all()
        return [ProveedorOut.model_validate(p) for p in proveedores]

    def crear_proveedor(self, datos: ProveedorCreate) -> ProveedorOut:
        """Crea un proveedor validando que el código no esté repetido."""
        if self.db.query(Proveedor).filter_by(codigo=datos.codigo.upper()).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe proveedor con código {datos.codigo}",
            )
        proveedor = Proveedor(
            codigo=datos.codigo.upper().strip(),
            nombre=datos.nombre.strip(),
            pais=datos.pais.strip(),
        )
        self.db.add(proveedor)
        self.db.commit()
        self.db.refresh(proveedor)
        return ProveedorOut.model_validate(proveedor)

    def listar_config_transito(self) -> list[ConfigTransitoOut]:
        """Devuelve la configuración de días por hito, sembrándola si falta."""
        seed_config_transito(self.db)
        configs = (
            self.db.query(ConfigTransito)
            .order_by(ConfigTransito.estado_codigo)
            .all()
        )
        from app.config import ESTADOS_LOGISTICOS

        nombre_map = {e["codigo"]: e["nombre"] for e in ESTADOS_LOGISTICOS}
        return [
            ConfigTransitoOut(
                estado_codigo=c.estado_codigo,
                nombre_estado=nombre_map.get(c.estado_codigo, c.estado_codigo),
                dias_estimados=c.dias_estimados,
            )
            for c in configs
        ]

    def actualizar_config_transito(
        self, items: list[ConfigTransitoUpdate]
    ) -> list[ConfigTransitoOut]:
        """Actualiza los días estimados de los hitos recibidos."""
        for item in items:
            config = (
                self.db.query(ConfigTransito)
                .filter_by(estado_codigo=item.estado_codigo)
                .first()
            )
            if config:
                config.dias_estimados = item.dias_estimados
        self.db.commit()
        return self.listar_config_transito()
