"""Registro de rutas API."""

from app.routes.acceso_routes import router as acceso_router
from app.routes.auth_routes import router as auth_router
from app.routes.catalogo_routes import router as catalogo_router
from app.routes.dashboard_routes import router as dashboard_router
from app.routes.escaneo_web_routes import router as escaneo_web_router
from app.routes.orden_routes import router as orden_router

__all__ = [
    "acceso_router",
    "auth_router",
    "orden_router",
    "catalogo_router",
    "dashboard_router",
    "escaneo_web_router",
]
