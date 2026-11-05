"""Módulo web para formulario de escaneo de Órdenes de Compra.

El formulario exige sesión iniciada en el panel: sin cookie válida, el
navegador se redirige a ``login.html`` y, al entrar, vuelve a esta página.
Así nadie puede avanzar una OC desde internet sin estar autenticado.
"""

from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.usuario import Usuario
from app.security import get_current_user
from app.services.tracking_service import TrackingService

router = APIRouter(tags=["Escaneo web"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# A dónde se envía al usuario sin sesión (vuelve aquí después del login).
URL_LOGIN = "/login.html?next=/web/escaneo"


def _usuario_en_sesion(request: Request, db: Session) -> Usuario | None:
    """Devuelve el usuario autenticado, o None si no hay sesión válida.

    Reutiliza ``get_current_user`` (la misma validación del panel), pero en vez
    de responder 401 en JSON permite redirigir al formulario de login.
    """
    try:
        return get_current_user(request, db)
    except HTTPException:
        return None


@router.get("/web/escaneo", response_class=HTMLResponse)
def mostrar_formulario_escaneo(request: Request, db: Session = Depends(get_db)):
    """Muestra el formulario web de escaneo (GET); sin sesión redirige al login."""
    if _usuario_en_sesion(request, db) is None:
        return RedirectResponse(url=URL_LOGIN, status_code=303)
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
    usuario = _usuario_en_sesion(request, db)
    if usuario is None:
        return RedirectResponse(url=URL_LOGIN, status_code=303)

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
            # El historial guarda quién escaneó de verdad.
            usuario=usuario.username,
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
