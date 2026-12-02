"""Módulo web para formulario de escaneo de Órdenes de Compra.

El formulario exige sesión iniciada en el panel: sin cookie válida, el
navegador se redirige a ``login.html`` y, al entrar, vuelve a esta página.
Así nadie puede avanzar una OC desde internet sin estar autenticado. Además,
como escanear modifica la OC, solo un administrador puede usarlo: con rol
"usuario" se muestra el aviso y la OC no se toca.
"""

from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.usuario import ROL_ADMINISTRADOR, Usuario
from app.security import get_current_user
from app.services.tracking_service import TrackingService

router = APIRouter(tags=["Escaneo web"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# A dónde se envía al usuario sin sesión (vuelve aquí después del login).
URL_LOGIN = "/login.html?next=/web/escaneo"

MENSAJE_SOLO_CONSULTA = (
    "Tu rol solo permite consultar. Pide a un administrador que registre el escaneo."
)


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
    usuario = _usuario_en_sesion(request, db)
    if usuario is None:
        return RedirectResponse(url=URL_LOGIN, status_code=303)
    contexto = {}
    if usuario.rol != ROL_ADMINISTRADOR:
        contexto = {"error": MENSAJE_SOLO_CONSULTA, "solo_consulta": True}
    return templates.TemplateResponse(
        request=request,
        name="escaneo_web.html",
        context=contexto,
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
    if usuario.rol != ROL_ADMINISTRADOR:
        contexto.update(error=MENSAJE_SOLO_CONSULTA, solo_consulta=True)
        return templates.TemplateResponse(
            request=request,
            name="escaneo_web.html",
            context=contexto,
            status_code=403,
        )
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
