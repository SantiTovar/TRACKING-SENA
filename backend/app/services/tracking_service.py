"""Módulo de gestión y trazabilidad de Órdenes de Compra (OC).

Contiene las reglas de negocio del flujo logístico de la app Tracking Logístico:

* Registro de una OC con su fecha estimada de entrega.
* Avance secuencial de la OC por los 6 hitos logísticos, ya sea desde el
  panel administrativo o por escaneo del código de barras.
* Consulta de la OC y de su línea de tiempo pública.

Las rutas (``app/routes/orden_routes.py``) solo reciben la petición HTTP y
delegan aquí; así la lógica queda en un solo lugar y se puede probar sin
levantar el servidor (ver ``tests/test_tracking.py``).
"""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.config import ESTADOS_LOGISTICOS, hoy
from app.config import nombre_estado as _nombre_estado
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
from app.services.semaforo import calcular_urgencia, dias_restantes, porcentaje_avance
from app.services.transito_service import calcular_transito

# Estado con el que nace toda OC (primer hito de ESTADOS_LOGISTICOS).
ESTADO_INICIAL = "CREACION"


# Funciones auxiliares sobre la secuencia de estados


def _normalizar_numero_oc(numero_oc: str) -> str:
    """Estandariza el número de OC (mayúsculas y sin espacios en los extremos).

    Se aplica tanto al guardar como al buscar, para que "oc-001 " y "OC-001"
    se traten como la misma orden.
    """
    return numero_oc.upper().strip()


def _indice_estado(codigo: str) -> int:
    """Devuelve la posición (0 a 5) del estado dentro de la secuencia.

    Raises:
        ValueError: si el código no pertenece a ESTADOS_LOGISTICOS.
    """
    for idx, estado in enumerate(ESTADOS_LOGISTICOS):
        if estado["codigo"] == codigo:
            return idx
    raise ValueError(f"Estado desconocido: {codigo}")


def _siguiente_estado(codigo_actual: str) -> str | None:
    """Devuelve el código del siguiente hito, o None si ya está en el último.

    Esta función garantiza la regla principal del negocio: una OC solo puede
    avanzar al hito inmediatamente siguiente (no se saltan ni se devuelven).
    """
    idx = _indice_estado(codigo_actual)
    if idx >= len(ESTADOS_LOGISTICOS) - 1:
        return None
    return ESTADOS_LOGISTICOS[idx + 1]["codigo"]


# Conversión de modelos ORM a esquemas de salida (Pydantic)


def _historial_a_out(registro: HistorialTracking) -> HistorialOut:
    """Convierte un registro del historial al esquema de respuesta."""
    return HistorialOut(
        id=registro.id,
        estado=registro.estado,
        nombre_estado=_nombre_estado(registro.estado),
        fecha_registro=registro.fecha_registro,
        observaciones=registro.observaciones,
        usuario=registro.usuario,
    )


# Textos que el sistema escribe solo en el historial; no son novedades del usuario.
_NOTAS_AUTOMATICAS = ("Orden registrada.", "Escaneo en ")


def _ultima_observacion(orden: OrdenCompra) -> str | None:
    """Devuelve la novedad más reciente escrita por un usuario en el hito actual.

    Se ignoran las notas automáticas (registro de la OC, escaneo sin comentario)
    y las de hitos anteriores, para que el cuadro general muestre solo lo que
    afecta a la OC hoy.
    """
    notas = [
        h
        for h in orden.historial
        if h.estado == orden.estado_actual
        and h.observaciones
        and h.observaciones.strip()
        and not h.observaciones.startswith(_NOTAS_AUTOMATICAS)
    ]
    if not notas:
        return None
    return max(notas, key=lambda h: (h.fecha_registro, h.id)).observaciones.strip()


def _indicadores(estado_actual: str, fecha_entrega) -> dict:
    """Urgencia, días restantes y avance de una OC, calculados en el backend."""
    return {
        "urgencia": calcular_urgencia(estado_actual, fecha_entrega),
        "dias_restantes": dias_restantes(fecha_entrega),
        "progreso": porcentaje_avance(estado_actual),
    }


def _valor_a_float(valor) -> float | None:
    """Convierte el valor declarado (Decimal en BD) a float para el JSON."""
    return float(valor) if valor else None


def _orden_a_out(orden: OrdenCompra) -> OrdenCompraOut:
    """Convierte una OC (con sus relaciones cargadas) al esquema de detalle."""
    return OrdenCompraOut(
        id=orden.id,
        numero_oc=orden.numero_oc,
        fecha_creacion=orden.fecha_creacion,
        estado_actual=orden.estado_actual,
        nombre_estado_actual=_nombre_estado(orden.estado_actual),
        unidades=orden.unidades,
        tipo_mercancia=orden.tipo_mercancia,
        valor_declarado=_valor_a_float(orden.valor_declarado),
        dias_transito_estimado=orden.dias_transito_estimado,
        fecha_entrega_estimada=orden.fecha_entrega_estimada,
        tienda=orden.tienda,
        proveedor=orden.proveedor,
        agrupacion=orden.agrupacion,
        historial=[_historial_a_out(h) for h in orden.historial],
        **_indicadores(orden.estado_actual, orden.fecha_entrega_estimada),
    )


# Servicio principal


class TrackingService:
    """Capa de servicio con las reglas de negocio del flujo logístico de OC.

    Se crea una instancia por petición, recibiendo la sesión de base de datos
    que entrega la dependencia ``get_db`` de FastAPI.
    """

    def __init__(self, db: Session):
        """Guarda la sesión de base de datos que usarán todos los métodos."""
        self.db = db

    # Consultas de apoyo

    def listar_tiendas(self) -> list[Tienda]:
        """Lista las tiendas activas ordenadas por nombre."""
        return (
            self.db.query(Tienda)
            .filter(Tienda.activa.is_(True))
            .order_by(Tienda.nombre)
            .all()
        )

    def listar_proveedores(self) -> list[Proveedor]:
        """Lista los proveedores activos ordenados por nombre."""
        return (
            self.db.query(Proveedor)
            .filter(Proveedor.activo.is_(True))
            .order_by(Proveedor.nombre)
            .all()
        )

    def _consulta_orden_completa(self):
        """Arma la consulta de OC cargando de una vez todas sus relaciones.

        ``joinedload`` trae tienda, proveedor, agrupación e historial en la
        misma consulta SQL y evita el problema de "N+1 consultas".
        """
        return self.db.query(OrdenCompra).options(
            joinedload(OrdenCompra.tienda),
            joinedload(OrdenCompra.proveedor),
            joinedload(OrdenCompra.agrupacion),
            joinedload(OrdenCompra.historial),
        )

    # Registro de órdenes

    def listar_ordenes(self) -> list[OrdenResumenOut]:
        """Lista todas las OC (la más reciente primero) en formato resumen."""
        ordenes = (
            self.db.query(OrdenCompra)
            .options(
                joinedload(OrdenCompra.tienda),
                joinedload(OrdenCompra.proveedor),
                joinedload(OrdenCompra.agrupacion),
                joinedload(OrdenCompra.historial),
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
                valor_declarado=_valor_a_float(o.valor_declarado),
                agrupacion_codigo=o.agrupacion.codigo if o.agrupacion else None,
                dias_transito_estimado=o.dias_transito_estimado,
                fecha_entrega_estimada=o.fecha_entrega_estimada,
                tienda_codigo=o.tienda.codigo,
                tienda_ciudad=o.tienda.ciudad,
                proveedor_pais=o.proveedor.pais,
                ultima_observacion=_ultima_observacion(o),
                **_indicadores(o.estado_actual, o.fecha_entrega_estimada),
            )
            for o in ordenes
        ]

    def crear_orden(self, datos: OrdenCompraCreate, usuario: str = "sistema") -> OrdenCompraOut:
        """Registra una nueva OC en el hito CREACION.

        Pasos:
            1. Valida que el número de OC no exista (409 si está repetido).
            2. Valida que la tienda y el proveedor existan (404 si no).
            3. Calcula los días de tránsito y la fecha estimada de entrega
               según la configuración por hito y el país del proveedor.
            4. Guarda la OC y su primer registro en el historial.

        Raises:
            HTTPException: 409 por OC duplicada, 404 por tienda o proveedor
                inexistente.
        """
        numero_oc = _normalizar_numero_oc(datos.numero_oc)

        # 1. El número de OC es único en todo el sistema.
        if self.db.query(OrdenCompra).filter_by(numero_oc=numero_oc).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe una OC con número {numero_oc}",
            )

        # 2. Integridad con los catálogos.
        tienda = self.db.get(Tienda, datos.tienda_id)
        if not tienda:
            raise HTTPException(status_code=404, detail="Tienda no encontrada")

        proveedor = self.db.get(Proveedor, datos.proveedor_id)
        if not proveedor:
            raise HTTPException(status_code=404, detail="Proveedor no encontrado")

        # 3. Si no se envía fecha, la OC se crea con la fecha de hoy (del negocio).
        fecha_oc = datos.fecha_creacion or hoy()
        dias_total, fecha_entrega = calcular_transito(self.db, proveedor, fecha_oc)

        # 4. Guardar la orden...
        orden = OrdenCompra(
            numero_oc=numero_oc,
            fecha_creacion=fecha_oc,
            tienda_id=datos.tienda_id,
            proveedor_id=datos.proveedor_id,
            agrupacion_id=datos.agrupacion_id,
            unidades=datos.unidades or 0,
            tipo_mercancia=datos.tipo_mercancia,
            valor_declarado=datos.valor_declarado,
            estado_actual=ESTADO_INICIAL,
            dias_transito_estimado=dias_total,
            fecha_entrega_estimada=fecha_entrega,
        )
        self.db.add(orden)
        # flush() envía el INSERT sin cerrar la transacción, para obtener
        # orden.id y usarlo en el historial antes del commit.
        self.db.flush()

        # ...y su primer hito en el historial (misma transacción).
        historial = HistorialTracking(
            orden_id=orden.id,
            estado=ESTADO_INICIAL,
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

    # Avance de estado (escaneo o panel)

    def _avanzar(
        self,
        orden: OrdenCompra,
        observaciones: str | None,
        usuario: str | None,
        mensaje_fin: str,
    ) -> str:
        """Mueve la OC al siguiente hito y deja la traza en el historial.

        Lógica común de ``registrar_escaneo`` y ``avanzar_estado``.

        Returns:
            El código del nuevo estado de la OC.

        Raises:
            HTTPException: 400 si la OC ya está en el último hito.
        """
        siguiente = _siguiente_estado(orden.estado_actual)
        if siguiente is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=mensaje_fin,
            )

        # Cambiar el estado y registrar el hito se guardan juntos en un
        # único commit: o quedan ambos, o ninguno.
        orden.estado_actual = siguiente
        self.db.add(
            HistorialTracking(
                orden_id=orden.id,
                estado=siguiente,
                observaciones=observaciones,
                usuario=usuario,
            )
        )
        self.db.commit()
        return siguiente

    def registrar_escaneo(
        self,
        numero_oc: str,
        punto_escaneo: str = "CEDI",
        observaciones: str | None = None,
        usuario: str | None = None,
    ) -> dict:
        """Avanza la OC al leer su código de barras en un punto logístico.

        Es el mecanismo principal de actualización en la operación real: cada
        vez que la mercancía pasa por un punto (CEDI, puerto, tienda) se
        escanea la OC y esta avanza un hito.

        Args:
            numero_oc: número leído del código de barras.
            punto_escaneo: lugar donde se escaneó (por defecto "CEDI").
            observaciones: nota opcional; si no llega se genera una.
            usuario: quién escaneó (lo pone la ruta a partir de la sesión).

        Returns:
            Diccionario con el estado anterior, el nuevo y un mensaje.

        Raises:
            HTTPException: 404 si la OC no existe, 400 si ya terminó.
        """
        orden = (
            self.db.query(OrdenCompra)
            .options(joinedload(OrdenCompra.historial))
            .filter(OrdenCompra.numero_oc == _normalizar_numero_oc(numero_oc))
            .first()
        )
        if not orden:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontró la OC {numero_oc}",
            )

        estado_anterior = orden.estado_actual
        siguiente = self._avanzar(
            orden,
            observaciones=observaciones or f"Escaneo en {punto_escaneo}",
            usuario=usuario or f"escaneo-{punto_escaneo}",
            mensaje_fin="La orden ya completó todos los hitos logísticos",
        )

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

    def avanzar_estado(
        self,
        orden_id: int,
        observaciones: str | None = None,
        usuario: str = "admin",
    ) -> OrdenCompraOut:
        """Avanza manualmente la OC desde el panel administrativo.

        Raises:
            HTTPException: 404 si la OC no existe, 400 si ya está en el
                último hito.
        """
        orden = (
            self.db.query(OrdenCompra)
            .options(joinedload(OrdenCompra.historial))
            .filter(OrdenCompra.id == orden_id)
            .first()
        )
        if not orden:
            raise HTTPException(status_code=404, detail="Orden no encontrada")

        self._avanzar(
            orden,
            observaciones=observaciones,
            usuario=usuario,
            mensaje_fin="La orden ya alcanzó el último hito logístico",
        )
        return self.obtener_orden_por_id(orden.id)

    # Consulta de la orden y su línea de tiempo

    def obtener_orden_por_id(self, orden_id: int) -> OrdenCompraOut:
        """Devuelve el detalle de una OC por su id interno.

        Raises:
            HTTPException: 404 si la OC no existe.
        """
        orden = (
            self._consulta_orden_completa()
            .filter(OrdenCompra.id == orden_id)
            .first()
        )
        if not orden:
            raise HTTPException(status_code=404, detail="Orden no encontrada")
        return _orden_a_out(orden)

    def obtener_orden_por_numero(self, numero_oc: str) -> OrdenCompraOut:
        """Devuelve el detalle de una OC por su número (el que ve el usuario).

        Raises:
            HTTPException: 404 si la OC no existe.
        """
        orden = (
            self._consulta_orden_completa()
            .filter(OrdenCompra.numero_oc == _normalizar_numero_oc(numero_oc))
            .first()
        )
        if not orden:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontró la OC {numero_oc}",
            )
        return _orden_a_out(orden)

    def obtener_timeline(self, numero_oc: str) -> TrackingTimelineOut:
        """Arma la línea de tiempo de la OC para la consulta pública.

        Recorre los hitos y marca cada uno como:
            * ``completado``: hitos anteriores al estado actual.
            * ``activo``: el hito en el que está la OC ahora.
            * ``pendiente``: hitos que aún no se alcanzan.

        A cada hito alcanzado le asigna la fecha en que se registró en el
        historial, para pintarla en ``tracking.html``.
        """
        orden_out = self.obtener_orden_por_numero(numero_oc)
        indice_actual = _indice_estado(orden_out.estado_actual)
        # En el último hito la OC ya está entregada: nada queda en curso.
        orden_cerrada = indice_actual == len(ESTADOS_LOGISTICOS) - 1

        # Fecha del primer registro de cada estado en el historial.
        fechas_por_estado: dict = {}
        for registro in orden_out.historial:
            fechas_por_estado.setdefault(registro.estado, registro.fecha_registro)

        hitos = []
        for idx, estado in enumerate(ESTADOS_LOGISTICOS):
            if idx < indice_actual or orden_cerrada:
                estado_hito = "completado"
            elif idx == indice_actual:
                estado_hito = "activo"
            else:
                estado_hito = "pendiente"

            fecha_hito = fechas_por_estado.get(estado["codigo"])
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
            urgencia=orden_out.urgencia,
            dias_restantes=orden_out.dias_restantes,
            progreso=orden_out.progreso,
            hitos=hitos,
            # Consulta pública: no se expone qué cuenta interna registró cada hito.
            historial=[h.model_copy(update={"usuario": None}) for h in orden_out.historial],
        )
