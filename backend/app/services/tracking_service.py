"""Servicios de lógica de negocio para tracking logístico."""

from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.config import ESTADOS_LOGISTICOS
from app.config import hoy
from app.config import nombre_estado as _nombre_estado
from app.services.semaforo import calcular_semaforo, porcentaje_avance
from app.services.transito_service import calcular_transito
from app.models.historial_tracking import HistorialTracking
from app.models.orden_compra import OrdenCompra
from app.models.proveedor import Proveedor
from app.models.tienda import Tienda
from app.schemas.tracking import (
    HistorialOut,
    OrdenCompraCreate,
    OrdenCompraOut,
    OrdenResumenOut,
    TrackingTimelineOut,
)


def normalizar_numero_oc(numero_oc: str) -> str:
    """Forma canónica del número de OC: así se guarda y así se compara."""
    return numero_oc.upper().strip()


def _indice_estado(codigo: str) -> int:
    for idx, estado in enumerate(ESTADOS_LOGISTICOS):
        if estado["codigo"] == codigo:
            return idx
    raise ValueError(f"Estado desconocido: {codigo}")


def _siguiente_estado(codigo_actual: str) -> str | None:
    idx = _indice_estado(codigo_actual)
    if idx >= len(ESTADOS_LOGISTICOS) - 1:
        return None
    return ESTADOS_LOGISTICOS[idx + 1]["codigo"]


def _historial_a_out(registro: HistorialTracking) -> HistorialOut:
    return HistorialOut(
        id=registro.id,
        estado=registro.estado,
        nombre_estado=_nombre_estado(registro.estado),
        fecha_registro=registro.fecha_registro,
        observaciones=registro.observaciones,
        usuario=registro.usuario,
    )


def _orden_a_out(orden: OrdenCompra) -> OrdenCompraOut:
    return OrdenCompraOut(
        id=orden.id,
        numero_oc=orden.numero_oc,
        fecha_creacion=orden.fecha_creacion,
        estado_actual=orden.estado_actual,
        nombre_estado_actual=_nombre_estado(orden.estado_actual),
        unidades=orden.unidades,
        tipo_mercancia=orden.tipo_mercancia,
        valor_declarado=float(orden.valor_declarado) if orden.valor_declarado else None,
        dias_transito_estimado=orden.dias_transito_estimado,
        fecha_entrega_estimada=orden.fecha_entrega_estimada,
        tienda=orden.tienda,
        proveedor=orden.proveedor,
        agrupacion=orden.agrupacion,
        historial=[_historial_a_out(h) for h in orden.historial],
    )


class TrackingService:
    """Capa de servicio: reglas de negocio del flujo logístico."""

    def __init__(self, db: Session):
        self.db = db

    def listar_tiendas(self) -> list[Tienda]:
        return (
            self.db.query(Tienda)
            .filter(Tienda.activa.is_(True))
            .order_by(Tienda.nombre)
            .all()
        )

    def listar_proveedores(self) -> list[Proveedor]:
        return (
            self.db.query(Proveedor)
            .filter(Proveedor.activo.is_(True))
            .order_by(Proveedor.nombre)
            .all()
        )

    def listar_ordenes(self) -> list[OrdenResumenOut]:
        ordenes = (
            self.db.query(OrdenCompra)
            .options(
                joinedload(OrdenCompra.tienda),
                joinedload(OrdenCompra.proveedor),
                joinedload(OrdenCompra.agrupacion),
            )
            .order_by(OrdenCompra.created_at.desc())
            .all()
        )
        return [
            OrdenResumenOut(
                id=o.id,
                numero_oc=o.numero_oc,
                fecha_creacion=o.fecha_creacion,
                estado_actual=o.estado_actual,
                nombre_estado_actual=_nombre_estado(o.estado_actual),
                tienda_nombre=o.tienda.nombre,
                proveedor_nombre=o.proveedor.nombre,
                unidades=o.unidades,
                tipo_mercancia=o.tipo_mercancia,
                valor_declarado=float(o.valor_declarado) if o.valor_declarado else None,
                agrupacion_codigo=o.agrupacion.codigo if o.agrupacion else None,
                dias_transito_estimado=o.dias_transito_estimado,
                fecha_entrega_estimada=o.fecha_entrega_estimada,
                semaforo=calcular_semaforo(o.estado_actual, o.fecha_entrega_estimada),
                progreso=porcentaje_avance(o.estado_actual),
            )
            for o in ordenes
        ]

    def crear_orden(
        self,
        datos: OrdenCompraCreate,
        usuario: str = "sistema",
    ) -> OrdenCompraOut:
        # Se normaliza ANTES de comparar: si no, "oc-001" pasaba el chequeo
        # contra "OC-001" ya guardada y reventaba en la restricción UNIQUE (500).
        numero_oc = normalizar_numero_oc(datos.numero_oc)
        if self.db.query(OrdenCompra).filter_by(numero_oc=numero_oc).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe una OC con número {numero_oc}",
            )

        tienda = self.db.get(Tienda, datos.tienda_id)
        if not tienda:
            raise HTTPException(status_code=404, detail="Tienda no encontrada")

        proveedor = self.db.get(Proveedor, datos.proveedor_id)
        if not proveedor:
            raise HTTPException(status_code=404, detail="Proveedor no encontrado")

        fecha_oc = datos.fecha_creacion or hoy()
        dias_total, fecha_entrega = calcular_transito(self.db, proveedor, fecha_oc)

        orden = OrdenCompra(
            numero_oc=numero_oc,
            fecha_creacion=fecha_oc,
            tienda_id=datos.tienda_id,
            proveedor_id=datos.proveedor_id,
            agrupacion_id=datos.agrupacion_id,
            unidades=datos.unidades or 0,
            tipo_mercancia=datos.tipo_mercancia,
            valor_declarado=datos.valor_declarado,
            estado_actual="CREACION",
            dias_transito_estimado=dias_total,
            fecha_entrega_estimada=fecha_entrega,
        )
        self.db.add(orden)
        self.db.flush()

        historial = HistorialTracking(
            orden_id=orden.id,
            estado="CREACION",
            observaciones=(
                datos.observaciones
                or f"Orden registrada. Entrega estimada: {fecha_entrega.isoformat()} "
                f"({dias_total} días)"
            ),
            usuario=usuario,
        )
        self.db.add(historial)
        self.db.commit()
        self.db.refresh(orden)

        return self.obtener_orden_por_id(orden.id)

    def registrar_escaneo(
        self,
        numero_oc: str,
        punto_escaneo: str = "CEDI",
        observaciones: str | None = None,
        usuario: str = "sistema",
    ) -> dict:
        """
        Avanza el estado al escanear el código de barras de la OC.
        Este es el mecanismo principal de actualización en operación real.
        """
        orden = (
            self.db.query(OrdenCompra)
            .options(joinedload(OrdenCompra.historial))
            .filter(OrdenCompra.numero_oc == normalizar_numero_oc(numero_oc))
            .first()
        )
        if not orden:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontró la OC {numero_oc}",
            )

        estado_anterior = orden.estado_actual
        siguiente = _siguiente_estado(estado_anterior)
        if siguiente is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La orden ya completó todos los hitos logísticos",
            )

        obs = observaciones or f"Escaneo en {punto_escaneo}"

        orden.estado_actual = siguiente
        self.db.add(
            HistorialTracking(
                orden_id=orden.id,
                estado=siguiente,
                observaciones=obs,
                usuario=usuario,
            )
        )
        self.db.commit()

        return {
            "numero_oc": orden.numero_oc,
            "estado_anterior": estado_anterior,
            "estado_actual": siguiente,
            "nombre_estado_actual": _nombre_estado(siguiente),
            "mensaje": (
                f"OC {orden.numero_oc} avanzó de "
                f"{_nombre_estado(estado_anterior)} a {_nombre_estado(siguiente)}"
            ),
        }

    def obtener_orden_por_id(self, orden_id: int) -> OrdenCompraOut:
        orden = (
            self.db.query(OrdenCompra)
            .options(
                joinedload(OrdenCompra.tienda),
                joinedload(OrdenCompra.proveedor),
                joinedload(OrdenCompra.agrupacion),
                joinedload(OrdenCompra.historial),
            )
            .filter(OrdenCompra.id == orden_id)
            .first()
        )
        if not orden:
            raise HTTPException(status_code=404, detail="Orden no encontrada")
        return _orden_a_out(orden)

    def obtener_orden_por_numero(self, numero_oc: str) -> OrdenCompraOut:
        orden = (
            self.db.query(OrdenCompra)
            .options(
                joinedload(OrdenCompra.tienda),
                joinedload(OrdenCompra.proveedor),
                joinedload(OrdenCompra.agrupacion),
                joinedload(OrdenCompra.historial),
            )
            .filter(OrdenCompra.numero_oc == normalizar_numero_oc(numero_oc))
            .first()
        )
        if not orden:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontró la OC {numero_oc}",
            )
        return _orden_a_out(orden)

    def avanzar_estado(
        self,
        orden_id: int,
        observaciones: str | None = None,
        usuario: str = "sistema",
    ) -> OrdenCompraOut:
        orden = (
            self.db.query(OrdenCompra)
            .options(joinedload(OrdenCompra.historial))
            .filter(OrdenCompra.id == orden_id)
            .first()
        )
        if not orden:
            raise HTTPException(status_code=404, detail="Orden no encontrada")

        siguiente = _siguiente_estado(orden.estado_actual)
        if siguiente is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La orden ya alcanzó el último hito logístico",
            )

        orden.estado_actual = siguiente
        historial = HistorialTracking(
            orden_id=orden.id,
            estado=siguiente,
            observaciones=observaciones,
            usuario=usuario,
        )
        self.db.add(historial)
        self.db.commit()

        return self.obtener_orden_por_id(orden.id)

    def obtener_timeline(self, numero_oc: str) -> TrackingTimelineOut:
        orden_out = self.obtener_orden_por_numero(numero_oc)
        indice_actual = _indice_estado(orden_out.estado_actual)
        # Al llegar al último hito (ENTREGADO) la OC está cerrada: nada queda "en curso".
        orden_cerrada = indice_actual == len(ESTADOS_LOGISTICOS) - 1

        hitos = []
        for idx, estado in enumerate(ESTADOS_LOGISTICOS):
            if idx < indice_actual or orden_cerrada:
                estado_hito = "completado"
            elif idx == indice_actual:
                estado_hito = "activo"
            else:
                estado_hito = "pendiente"

            fecha_hito = None
            for registro in orden_out.historial:
                if registro.estado == estado["codigo"]:
                    fecha_hito = registro.fecha_registro
                    break

            hitos.append(
                {
                    "codigo": estado["codigo"],
                    "nombre": estado["nombre"],
                    "orden": estado["orden"],
                    "icono": estado["icono"],
                    "estado_visual": estado_hito,
                    "fecha": fecha_hito.isoformat() if fecha_hito else None,
                }
            )

        return TrackingTimelineOut(
            numero_oc=orden_out.numero_oc,
            estado_actual=orden_out.estado_actual,
            nombre_estado_actual=orden_out.nombre_estado_actual,
            tienda=orden_out.tienda,
            proveedor=orden_out.proveedor,
            fecha_creacion=orden_out.fecha_creacion,
            dias_transito_estimado=orden_out.dias_transito_estimado,
            fecha_entrega_estimada=orden_out.fecha_entrega_estimada,
            semaforo=calcular_semaforo(orden_out.estado_actual, orden_out.fecha_entrega_estimada),
            progreso=porcentaje_avance(orden_out.estado_actual),
            hitos=hitos,
            # Endpoint público: no se expone qué cuenta interna registró cada hito.
            historial=[h.model_copy(update={"usuario": None}) for h in orden_out.historial],
        )
