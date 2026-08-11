"""Registro de rutas API."""

from app.routes.catalogo_routes import router as catalogo_router
from app.routes.dashboard_routes import router as dashboard_router
from app.routes.orden_routes import router as orden_router

__all__ = ["orden_router", "catalogo_router", "dashboard_router"]
