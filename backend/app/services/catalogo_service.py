"""CRUD de catálogos: tiendas, proveedores y tiempos de tránsito."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import nombre_estado
from app.models.config_transito import ConfigTransito
from app.models.estado_logistico import EstadoLogistico
from app.models.proveedor import Proveedor
from app.models.tienda import Tienda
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

    def _obtener_tienda_activa(self, tienda_id: int) -> Tienda:
        """Busca una tienda activa por id o responde 404."""
        tienda = self.db.query(Tienda).filter_by(id=tienda_id, activa=True).first()
        if not tienda:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No existe una tienda activa con id {tienda_id}",
            )
        return tienda

    def obtener_tienda(self, tienda_id: int) -> TiendaOut:
        """Consulta el detalle de una tienda por su id."""
        return TiendaOut.model_validate(self._obtener_tienda_activa(tienda_id))

    def actualizar_tienda(self, tienda_id: int, datos: TiendaUpdate) -> TiendaOut:
        """Actualiza únicamente los campos enviados (el código no se modifica)."""
        tienda = self._obtener_tienda_activa(tienda_id)
        cambios = datos.model_dump(exclude_unset=True)
        if cambios.get("nombre") is not None:
            tienda.nombre = cambios["nombre"].strip()
        if cambios.get("ciudad") is not None:
            tienda.ciudad = cambios["ciudad"].strip()
        if "direccion" in cambios:
            tienda.direccion = cambios["direccion"]
        self.db.commit()
        self.db.refresh(tienda)
        return TiendaOut.model_validate(tienda)

    def eliminar_tienda(self, tienda_id: int) -> None:
        """Eliminación lógica (activa = False) para conservar el historial de las OC."""
        tienda = self._obtener_tienda_activa(tienda_id)
        tienda.activa = False
        self.db.commit()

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

    def _obtener_proveedor_activo(self, proveedor_id: int) -> Proveedor:
        """Busca un proveedor activo por id o responde 404."""
        proveedor = self.db.query(Proveedor).filter_by(id=proveedor_id, activo=True).first()
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No existe un proveedor activo con id {proveedor_id}",
            )
        return proveedor

    def obtener_proveedor(self, proveedor_id: int) -> ProveedorOut:
        """Consulta el detalle de un proveedor por su id."""
        return ProveedorOut.model_validate(self._obtener_proveedor_activo(proveedor_id))

    def actualizar_proveedor(self, proveedor_id: int, datos: ProveedorUpdate) -> ProveedorOut:
        """Actualiza únicamente los campos enviados (el código no se modifica)."""
        proveedor = self._obtener_proveedor_activo(proveedor_id)
        cambios = datos.model_dump(exclude_unset=True)
        if cambios.get("nombre") is not None:
            proveedor.nombre = cambios["nombre"].strip()
        if cambios.get("pais") is not None:
            proveedor.pais = cambios["pais"].strip()
        self.db.commit()
        self.db.refresh(proveedor)
        return ProveedorOut.model_validate(proveedor)

    def eliminar_proveedor(self, proveedor_id: int) -> None:
        """Eliminación lógica (activo = False) para conservar el historial de las OC."""
        proveedor = self._obtener_proveedor_activo(proveedor_id)
        proveedor.activo = False
        self.db.commit()

    def listar_config_transito(self) -> list[ConfigTransitoOut]:
        """Devuelve la configuración de días por hito, sembrándola si falta."""
        seed_config_transito(self.db)
        configs = (
            self.db.query(ConfigTransito)
            .join(EstadoLogistico, EstadoLogistico.codigo == ConfigTransito.estado_codigo)
            .order_by(EstadoLogistico.orden_secuencial)  # orden del flujo, no alfabético
            .all()
        )
        return [
            ConfigTransitoOut(
                estado_codigo=c.estado_codigo,
                nombre_estado=nombre_estado(c.estado_codigo),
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
