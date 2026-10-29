"""Cuadro general — resumen de OCs y agrupaciones."""

from sqlalchemy.orm import Session, joinedload

from app.config import ESTADOS_LOGISTICOS
from app.models.agrupacion import Agrupacion
from app.models.orden_compra import OrdenCompra
from app.schemas.dashboard import (
    AgrupacionResumenOut,
    DashboardResumenOut,
    OrdenDashboardOut,
)


def _nombre_estado(codigo: str) -> str:
    for e in ESTADOS_LOGISTICOS:
        if e["codigo"] == codigo:
            return e["nombre"]
    return codigo


class DashboardService:
    """Cálculo de indicadores para el cuadro general de control."""

    def __init__(self, db: Session):
        """Recibe la sesión de base de datos de la petición."""
        self.db = db

    def obtener_resumen(self) -> DashboardResumenOut:
        """Calcula totales de órdenes, unidades, valor y distribución por estado."""
        ordenes = (
            self.db.query(OrdenCompra)
            .options(
                joinedload(OrdenCompra.tienda),
                joinedload(OrdenCompra.proveedor),
                joinedload(OrdenCompra.agrupacion),
            )
            .all()
        )

        por_estado: dict[str, int] = {e["codigo"]: 0 for e in ESTADOS_LOGISTICOS}
        tiendas_set: set[str] = set()
        total_unidades = 0
        valor_total = 0.0
        en_transito = 0

        for o in ordenes:
            por_estado[o.estado_actual] = por_estado.get(o.estado_actual, 0) + 1
            tiendas_set.add(o.tienda.nombre)
            total_unidades += o.unidades or 0
            valor_total += float(o.valor_declarado or 0)
            if o.estado_actual != "TRANSPORTE_FINAL":
                en_transito += 1

        agrupaciones_db = (
            self.db.query(Agrupacion)
            .options(
                joinedload(Agrupacion.ordenes).joinedload(OrdenCompra.tienda),
                joinedload(Agrupacion.ordenes).joinedload(OrdenCompra.proveedor),
            )
            .order_by(Agrupacion.created_at.desc())
            .all()
        )

        agrupaciones_resumen = []
        for ag in agrupaciones_db:
            if not ag.ordenes:
                continue
            agrupaciones_resumen.append(self._resumir_agrupacion(ag))

        sin_agrupacion = [o for o in ordenes if o.agrupacion_id is None]
        if sin_agrupacion:
            agrupaciones_resumen.append(
                AgrupacionResumenOut(
                    id=0,
                    codigo="SIN-AGRUPACION",
                    nombre="Órdenes sin agrupación",
                    total_ocs=len(sin_agrupacion),
                    total_unidades=sum(o.unidades or 0 for o in sin_agrupacion),
                    valor_total=sum(float(o.valor_declarado or 0) for o in sin_agrupacion),
                    tiendas_destino=sorted({o.tienda.nombre for o in sin_agrupacion}),
                    tipos_mercancia=sorted(
                        {o.tipo_mercancia for o in sin_agrupacion if o.tipo_mercancia}
                    ),
                    fecha_entrega_min=min(
                        (
                            o.fecha_entrega_estimada
                            for o in sin_agrupacion
                            if o.fecha_entrega_estimada
                        ),
                        default=None,
                    ),
                    fecha_entrega_max=max(
                        (
                            o.fecha_entrega_estimada
                            for o in sin_agrupacion
                            if o.fecha_entrega_estimada
                        ),
                        default=None,
                    ),
                    ordenes=[self._orden_a_dashboard(o) for o in sin_agrupacion],
                )
            )

        return DashboardResumenOut(
            total_ordenes=len(ordenes),
            total_agrupaciones=len(agrupaciones_db),
            total_tiendas_destino=len(tiendas_set),
            total_unidades=total_unidades,
            valor_declarado_total=valor_total,
            ordenes_en_transito=en_transito,
            por_estado=[
                {"codigo": k, "nombre": _nombre_estado(k), "cantidad": v}
                for k, v in por_estado.items()
            ],
            agrupaciones=agrupaciones_resumen,
        )

    def _resumir_agrupacion(self, ag: Agrupacion) -> AgrupacionResumenOut:
        fechas = [
            o.fecha_entrega_estimada
            for o in ag.ordenes
            if o.fecha_entrega_estimada
        ]
        return AgrupacionResumenOut(
            id=ag.id,
            codigo=ag.codigo,
            nombre=ag.nombre,
            total_ocs=len(ag.ordenes),
            total_unidades=sum(o.unidades or 0 for o in ag.ordenes),
            valor_total=sum(float(o.valor_declarado or 0) for o in ag.ordenes),
            tiendas_destino=sorted({o.tienda.nombre for o in ag.ordenes}),
            tipos_mercancia=sorted(
                {o.tipo_mercancia for o in ag.ordenes if o.tipo_mercancia}
            ),
            fecha_entrega_min=min(fechas) if fechas else None,
            fecha_entrega_max=max(fechas) if fechas else None,
            ordenes=[self._orden_a_dashboard(o) for o in ag.ordenes],
        )

    def _orden_a_dashboard(self, o: OrdenCompra) -> OrdenDashboardOut:
        return OrdenDashboardOut(
            numero_oc=o.numero_oc,
            unidades=o.unidades,
            tipo_mercancia=o.tipo_mercancia,
            valor_declarado=float(o.valor_declarado) if o.valor_declarado else None,
            tienda_nombre=o.tienda.nombre,
            tienda_ciudad=o.tienda.ciudad,
            proveedor_nombre=o.proveedor.nombre,
            estado_actual=o.estado_actual,
            nombre_estado_actual=_nombre_estado(o.estado_actual),
            fecha_creacion=o.fecha_creacion,
            fecha_entrega_estimada=o.fecha_entrega_estimada,
            dias_transito_estimado=o.dias_transito_estimado,
        )
