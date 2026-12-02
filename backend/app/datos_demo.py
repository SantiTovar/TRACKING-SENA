"""Datos de demostración: 20 órdenes de compra repartidas en todo el flujo.

Se cargan al iniciar la aplicación si ``CARGAR_DATOS_DEMO`` está activo (por
defecto sí). La carga es idempotente: si una OC ya existe por su número, no se
toca, así que reiniciar el servidor no duplica ni modifica nada.

Las fechas se calculan a partir de hoy, para que la demo siempre muestre OC
vencidas, urgentes, próximas, en fecha y entregadas, sin importar el día en
que se abra la aplicación.
"""

import logging
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.config import CODIGOS_ESTADO, hoy, settings
from app.models.agrupacion import Agrupacion
from app.models.historial_tracking import HistorialTracking
from app.models.orden_compra import OrdenCompra
from app.models.proveedor import Proveedor
from app.models.tienda import Tienda
from app.services.transito_service import calcular_transito, obtener_dias_por_estado

logger = logging.getLogger("tracking_sena")

TIENDAS_DEMO = [
    ("T001", "Tienda Centro Bogotá", "Bogotá", "Calle 72 # 10-20"),
    ("T002", "Tienda Medellín Norte", "Medellín", "Av. El Poblado # 5-40"),
    ("T003", "Tienda Cali Sur", "Cali", "Carrera 100 # 15-30"),
    ("T004", "Tienda Barranquilla Centro", "Barranquilla", "Calle 84 # 45-12"),
    ("T005", "Tienda Bucaramanga Cabecera", "Bucaramanga", "Carrera 33 # 48-10"),
]

PROVEEDORES_DEMO = [
    ("P001", "Global Supply Co.", "China"),
    ("P002", "Euro Logistics GmbH", "Alemania"),
    ("P003", "Andes Trading S.A.", "Colombia"),
    ("P004", "Shenzhen Electronics Ltd.", "China"),
    ("P005", "Textiles del Pacífico S.A.C.", "Perú"),
    ("P006", "Distribuidora Nacional S.A.S.", "Colombia"),
]

AGRUPACIONES_DEMO = [
    ("EMB-2026-11", "Embarque marítimo noviembre", "Contenedor 40 pies desde Shanghái"),
    ("EMB-2026-12", "Embarque marítimo diciembre", "Temporada navideña"),
    ("NAC-2026-12", "Despachos nacionales diciembre", "Reposición de inventario"),
]

# Cada OC: número, tienda, proveedor, agrupación, unidades, mercancía, valor en COP,
# días desde su creación, hito actual (1 a 6; el 6 es entregada) y novedad del hito actual.
# Los días desde la creación, comparados con el tránsito estimado (29 días si el
# proveedor es nacional y 36 si es importado), definen la urgencia de cada una.
ORDENES_DEMO = [
    ("4500091001", "T001", "P001", "EMB-2026-11", 120, "Electrodomésticos", 48_500_000, 40, 5,
     "Recibida en CEDI, en conteo y etiquetado"),
    ("4500091002", "T002", "P004", "EMB-2026-11", 300, "Celulares y accesorios", 96_000_000, 39,
     4, "Retenida en aduana por revisión documental"),
    ("4500091003", "T003", "P002", "EMB-2026-11", 80, "Herramientas eléctricas", 22_400_000, 38,
     5, "Lista para despacho, sin vehículo asignado"),
    ("4500091004", "T004", "P003", None, 45, "Productos de aseo", 3_150_000, 31, 5,
     "Tienda reprograma la recepción"),
    ("4500091005", "T005", "P006", "NAC-2026-12", 200, "Abarrotes", 8_900_000, 30, 5, None),
    ("4500091006", "T001", "P004", "EMB-2026-12", 150, "Portátiles", 210_000_000, 35, 4, None),
    ("4500091007", "T002", "P005", "EMB-2026-12", 500, "Prendas de algodón", 35_000_000, 34, 3,
     "Buque con un día de retraso en puerto de Callao"),
    ("4500091008", "T003", "P001", "EMB-2026-12", 60, "Pequeños electrodomésticos", 9_600_000,
     33, 4, None),
    ("4500091009", "T004", "P003", "NAC-2026-12", 90, "Calzado", 13_500_000, 26, 5, None),
    ("4500091010", "T005", "P002", None, 25, "Repuestos industriales", 41_000_000, 31, 3,
     "Documentos de importación en revisión"),
    ("4500091011", "T001", "P006", "NAC-2026-12", 400, "Bebidas", 12_000_000, 25, 4, None),
    ("4500091012", "T002", "P003", None, 75, "Muebles para el hogar", 27_750_000, 15, 3, None),
    ("4500091013", "T003", "P004", "EMB-2026-12", 220, "Televisores", 154_000_000, 20, 3, None),
    ("4500091014", "T004", "P001", None, 130, "Juguetes", 15_600_000, 12, 2, None),
    ("4500091015", "T005", "P005", "EMB-2026-12", 350, "Uniformes", 24_500_000, 5, 1, None),
    ("4500091016", "T001", "P002", None, 40, "Equipos médicos", 88_000_000, 2, 1,
     "Proveedor confirma despacho la próxima semana"),
    ("4500091017", "T002", "P006", "NAC-2026-12", 600, "Papelería", 6_600_000, 28, 6, None),
    ("4500091018", "T003", "P003", None, 150, "Artículos deportivos", 19_500_000, 32, 6, None),
    ("4500091019", "T004", "P004", "EMB-2026-11", 90, "Audífonos inalámbricos", 18_900_000, 45,
     6, None),
    ("4500091020", "T005", "P001", "EMB-2026-11", 70, "Iluminación LED", 7_700_000, 42, 6, None),
]

USUARIOS_HISTORIAL = ["admin", "coordinador"]


def _asegurar_catalogos(db: Session) -> tuple[dict, dict, dict]:
    """Crea las tiendas, proveedores y agrupaciones de la demo que falten.

    Las que ya existen (por código) no se modifican. Devuelve tres diccionarios
    código -> objeto para armar las órdenes.
    """
    tiendas = {t.codigo: t for t in db.query(Tienda).all()}
    for codigo, nombre, ciudad, direccion in TIENDAS_DEMO:
        if codigo not in tiendas:
            tiendas[codigo] = Tienda(codigo=codigo, nombre=nombre, ciudad=ciudad,
                                     direccion=direccion)
            db.add(tiendas[codigo])

    proveedores = {p.codigo: p for p in db.query(Proveedor).all()}
    for codigo, nombre, pais in PROVEEDORES_DEMO:
        if codigo not in proveedores:
            proveedores[codigo] = Proveedor(codigo=codigo, nombre=nombre, pais=pais)
            db.add(proveedores[codigo])

    agrupaciones = {a.codigo: a for a in db.query(Agrupacion).all()}
    for codigo, nombre, descripcion in AGRUPACIONES_DEMO:
        if codigo not in agrupaciones:
            agrupaciones[codigo] = Agrupacion(codigo=codigo, nombre=nombre,
                                              descripcion=descripcion)
            db.add(agrupaciones[codigo])

    db.flush()  # asigna los id antes de crear las órdenes
    return tiendas, proveedores, agrupaciones


def _momento(fecha, hora: int) -> datetime:
    """Fecha y hora en la zona del negocio, para el historial."""
    return datetime.combine(fecha, time(hora, 0), tzinfo=ZoneInfo(settings.app_timezone))


def cargar_datos_demo(db: Session) -> int:
    """Crea las OC de demostración que no existan todavía. Devuelve cuántas creó."""
    existentes = {
        n for (n,) in db.query(OrdenCompra.numero_oc)
        .filter(OrdenCompra.numero_oc.in_([o[0] for o in ORDENES_DEMO]))
    }
    pendientes = [o for o in ORDENES_DEMO if o[0] not in existentes]
    if not pendientes:
        return 0

    tiendas, proveedores, agrupaciones = _asegurar_catalogos(db)
    dias_por_hito = obtener_dias_por_estado(db)
    hoy_negocio = hoy()

    for k, (numero, t_cod, p_cod, ag_cod, unidades, mercancia, valor, dias_atras,
            hito, novedad) in enumerate(pendientes):
        proveedor = proveedores[p_cod]
        fecha_creacion = hoy_negocio - timedelta(days=dias_atras)
        dias_total, fecha_entrega = calcular_transito(db, proveedor, fecha_creacion)
        estado_actual = CODIGOS_ESTADO[hito - 1]

        orden = OrdenCompra(
            numero_oc=numero,
            fecha_creacion=fecha_creacion,
            tienda_id=tiendas[t_cod].id,
            proveedor_id=proveedor.id,
            agrupacion_id=agrupaciones[ag_cod].id if ag_cod else None,
            unidades=unidades,
            tipo_mercancia=mercancia,
            valor_declarado=valor,
            estado_actual=estado_actual,
            dias_transito_estimado=dias_total,
            fecha_entrega_estimada=fecha_entrega,
        )
        db.add(orden)
        db.flush()

        # Un registro por cada hito alcanzado, con fechas que avanzan según los
        # días configurados de cada etapa (sin pasar de hoy).
        momento = fecha_creacion
        for paso in range(hito):
            codigo = CODIGOS_ESTADO[paso]
            if paso > 0:
                momento = min(
                    momento + timedelta(days=dias_por_hito.get(CODIGOS_ESTADO[paso - 1], 1)),
                    hoy_negocio,
                )
            if paso == 0:
                nota = (f"Orden registrada. Entrega estimada: {fecha_entrega.isoformat()} "
                        f"({dias_total} días)")
            elif paso == hito - 1 and novedad:
                nota = novedad
            else:
                nota = None
            db.add(HistorialTracking(
                orden_id=orden.id,
                estado=codigo,
                fecha_registro=_momento(momento, 8 + paso),
                observaciones=nota,
                usuario=USUARIOS_HISTORIAL[(k + paso) % len(USUARIOS_HISTORIAL)],
            ))

    db.commit()
    logger.info("Datos de demostración: %s OC creadas.", len(pendientes))
    return len(pendientes)
