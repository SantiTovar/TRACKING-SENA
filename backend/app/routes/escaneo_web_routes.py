"""Módulo web para formulario de escaneo de Órdenes de Compra."""

from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.tracking_service import TrackingService

router = APIRouter(tags=["Escaneo web"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.get("/web/escaneo", response_class=HTMLResponse)
def mostrar_formulario_escaneo(request: Request):
    """Muestra el formulario web de escaneo (GET)."""
    return templates.TemplateResponse(
        request=request,
        name="escaneo_web.html",
        context={},
    )


@router.post("/web/escaneo", response_class=HTMLResponse)
def procesar_escaneo(
    request: Request,
    numero_oc: str = Form(...),
    punto_escaneo: str = Form("CEDI"),
    observaciones: str = Form(""),
    db: Session = Depends(get_db),
):
    """Procesa el formulario de escaneo (POST) y muestra el resultado o el error."""
    contexto = {
        "numero_oc": numero_oc,
        "punto_escaneo": punto_escaneo,
        "observaciones": observaciones,
    }
    try:
        resultado = TrackingService(db).registrar_escaneo(
            numero_oc=numero_oc,
            punto_escaneo=punto_escaneo,
            observaciones=observaciones or None,
        )
        contexto["resultado"] = resultado
    except Exception as exc:
        detalle = getattr(exc, "detail", str(exc))
        contexto["error"] = detalle

    return templates.TemplateResponse(
        request=request,
        name="escaneo_web.html",
        context=contexto,
    )
