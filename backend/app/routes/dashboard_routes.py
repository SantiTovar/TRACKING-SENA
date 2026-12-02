"""Rutas del cuadro general."""

from fastapi import APIRouter, Depends, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.usuario import Usuario
from app.schemas.dashboard import (
    AgrupacionCreate,
    AgrupacionOut,
    CargaMasivaResultado,
    DashboardResumenOut,
)
from app.security import get_current_user, require_admin
from app.services.agrupacion_service import AgrupacionService
from app.services.dashboard_service import DashboardService
from app.services.excel_import_service import ExcelImportService, generar_plantilla_excel

router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/resumen", response_model=DashboardResumenOut)
def obtener_resumen(db: Session = Depends(get_db)):
    """Devuelve los indicadores generales del cuadro de control."""
    return DashboardService(db).obtener_resumen()


@router.get("/agrupaciones", response_model=list[AgrupacionOut])
def listar_agrupaciones(db: Session = Depends(get_db)):
    """Lista las agrupaciones (lotes/embarques) registradas."""
    return AgrupacionService(db).listar()


@router.post(
    "/agrupaciones",
    response_model=AgrupacionOut,
    status_code=201,
    dependencies=[Depends(require_admin)],
)
def crear_agrupacion(datos: AgrupacionCreate, db: Session = Depends(get_db)):
    """Crea una agrupación para asociar varias OC."""
    return AgrupacionService(db).crear(datos)


@router.get("/plantilla-excel")
def descargar_plantilla():
    """Descarga la plantilla Excel para la carga masiva de órdenes."""
    contenido = generar_plantilla_excel()
    return Response(
        content=contenido,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=plantilla_oc.xlsx"},
    )


@router.post("/carga-excel", response_model=CargaMasivaResultado)
def cargar_excel(
    archivo: UploadFile,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_admin),
):
    """Importa órdenes de compra desde un archivo Excel (solo administrador).

    Es una función normal (no ``async``) porque leer el Excel y guardar en la
    base bloquean: así FastAPI la ejecuta en otro hilo y el servidor sigue
    atendiendo las demás peticiones.
    """
    return ExcelImportService(db).importar(archivo, usuario=usuario.username)
