"""Importación masiva de OCs desde Excel."""

import io
from datetime import date

from fastapi import HTTPException, UploadFile
from openpyxl import Workbook, load_workbook
from sqlalchemy.orm import Session

from app.models.proveedor import Proveedor
from app.models.tienda import Tienda
from app.schemas.dashboard import CargaMasivaResultado
from app.schemas.tracking import OrdenCompraCreate
from app.services.agrupacion_service import AgrupacionService
from app.services.tracking_service import TrackingService

COLUMNAS_ESPERADAS = {
    "numero_oc",
    "unidades",
    "tipo_mercancia",
    "valor_declarado",
    "proveedor_codigo",
    "tienda_codigo",
    "agrupacion_codigo",
    "observaciones",
}

MAX_BYTES_EXCEL = 5 * 1024 * 1024  # 5 MB
MAX_FILAS_EXCEL = 5000  # filas de datos, sin contar el encabezado


def generar_plantilla_excel() -> bytes:
    """Genera plantilla .xlsx para carga masiva."""
    wb = Workbook()
    ws = wb.active
    ws.title = "OrdenesCompra"
    headers = [
        "numero_oc",
        "unidades",
        "tipo_mercancia",
        "valor_declarado",
        "proveedor_codigo",
        "tienda_codigo",
        "agrupacion_codigo",
        "observaciones",
    ]
    ws.append(headers)
    ws.append([
        "OC-2026-001", 50, "Electrodomésticos", 1500000,
        "P001", "T001", "EMB-2026-01", "Lote enero",
    ])
    ws.append([
        "OC-2026-002", 30, "Textil", 800000,
        "P001", "T002", "EMB-2026-01", "",
    ])
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 18

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


class ExcelImportService:
    """Carga masiva de órdenes de compra desde un archivo Excel."""

    def __init__(self, db: Session):
        """Recibe la sesión de base de datos de la petición."""
        self.db = db

    def importar(self, archivo: UploadFile) -> CargaMasivaResultado:
        """Lee el Excel fila a fila, crea las OC válidas y reporta los errores."""
        if not archivo.filename or not archivo.filename.endswith((".xlsx", ".xls")):
            raise HTTPException(400, "Solo se aceptan archivos .xlsx")

        contenido = archivo.file.read()
        if len(contenido) > MAX_BYTES_EXCEL:
            raise HTTPException(
                400,
                f"El archivo supera el tamaño máximo permitido "
                f"({MAX_BYTES_EXCEL // (1024 * 1024)} MB).",
            )

        try:
            wb = load_workbook(io.BytesIO(contenido), read_only=True)
        except Exception as exc:
            raise HTTPException(400, f"Archivo Excel inválido: {exc}") from exc

        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if len(rows) < 2:
            raise HTTPException(400, "El archivo no tiene filas de datos")
        if len(rows) - 1 > MAX_FILAS_EXCEL:
            raise HTTPException(
                400,
                f"El archivo tiene demasiadas filas (máximo {MAX_FILAS_EXCEL}).",
            )

        headers = [str(h).strip().lower() if h else "" for h in rows[0]]
        col_map = {h: i for i, h in enumerate(headers) if h}

        if "numero_oc" not in col_map:
            raise HTTPException(400, "Falta columna obligatoria: numero_oc")

        tracking = TrackingService(self.db)
        agrupacion_svc = AgrupacionService(self.db)
        creadas = 0
        errores: list[str] = []
        agrupacion_usada: str | None = None

        for num_fila, row in enumerate(rows[1:], start=2):
            if not row or not row[col_map["numero_oc"]]:
                continue

            try:
                numero_oc = str(row[col_map["numero_oc"]]).strip()
                proveedor_codigo = (
                    str(row[col_map.get("proveedor_codigo", -1)] or "").strip().upper()
                )
                tienda_codigo = str(row[col_map.get("tienda_codigo", -1)] or "").strip().upper()

                if not proveedor_codigo or not tienda_codigo:
                    errores.append(
                        f"Fila {num_fila}: proveedor_codigo y tienda_codigo son obligatorios"
                    )
                    continue

                proveedor = (
                    self.db.query(Proveedor)
                    .filter(Proveedor.codigo == proveedor_codigo)
                    .first()
                )
                tienda = (
                    self.db.query(Tienda)
                    .filter(Tienda.codigo == tienda_codigo)
                    .first()
                )
                if not proveedor:
                    errores.append(f"Fila {num_fila}: proveedor {proveedor_codigo} no existe")
                    continue
                if not tienda:
                    errores.append(f"Fila {num_fila}: tienda {tienda_codigo} no existe")
                    continue

                agrupacion_id = None
                if "agrupacion_codigo" in col_map and row[col_map["agrupacion_codigo"]]:
                    ag_codigo = str(row[col_map["agrupacion_codigo"]]).strip()
                    ag = agrupacion_svc.obtener_o_crear_por_codigo(ag_codigo)
                    agrupacion_id = ag.id
                    agrupacion_usada = ag.codigo

                unidades = 0
                if "unidades" in col_map and row[col_map["unidades"]] is not None:
                    unidades = int(float(row[col_map["unidades"]]))

                valor = None
                if "valor_declarado" in col_map and row[col_map["valor_declarado"]] is not None:
                    valor = float(row[col_map["valor_declarado"]])

                tipo_merc = None
                if "tipo_mercancia" in col_map and row[col_map["tipo_mercancia"]]:
                    tipo_merc = str(row[col_map["tipo_mercancia"]]).strip()

                obs = None
                if "observaciones" in col_map and row[col_map["observaciones"]]:
                    obs = str(row[col_map["observaciones"]]).strip()

                tracking.crear_orden(
                    OrdenCompraCreate(
                        numero_oc=numero_oc,
                        fecha_creacion=date.today(),
                        tienda_id=tienda.id,
                        proveedor_id=proveedor.id,
                        agrupacion_id=agrupacion_id,
                        unidades=unidades,
                        tipo_mercancia=tipo_merc,
                        valor_declarado=valor,
                        observaciones=obs,
                    )
                )
                creadas += 1
            except Exception as exc:
                errores.append(f"Fila {num_fila}: {exc}")

        self.db.commit()
        return CargaMasivaResultado(
            creadas=creadas,
            errores=errores,
            agrupacion=agrupacion_usada,
        )
