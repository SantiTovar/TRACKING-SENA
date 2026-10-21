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
from app.security import get_current_user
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
    return DashboardService(db).obtener_resumen()


@router.get("/agrupaciones", response_model=list[AgrupacionOut])
def listar_agrupaciones(db: Session = Depends(get_db)):
    return AgrupacionService(db).listar()


@router.post("/agrupaciones", response_model=AgrupacionOut, status_code=201)
def crear_agrupacion(datos: AgrupacionCreate, db: Session = Depends(get_db)):
    return AgrupacionService(db).crear(datos)


@router.get("/plantilla-excel")
def descargar_plantilla():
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
    usuario: Usuario = Depends(get_current_user),
):
    # Función síncrona a propósito: el trabajo es bloqueante (openpyxl + BD) y
    # FastAPI la ejecuta en un hilo aparte sin congelar el resto del servidor.
    return ExcelImportService(db).importar(archivo, usuario=usuario.username)
