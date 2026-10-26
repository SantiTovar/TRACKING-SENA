"""Punto de entrada FastAPI - Tracking Logístico OC."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app import database
from app.config import Settings, settings
from app.database import Base
from app.models import (  # noqa: F401 (registra los modelos ORM)
    Agrupacion,
    ConfigTransito,
    EstadoLogistico,
    HistorialTracking,
    OrdenCompra,
    Proveedor,
    Tienda,
    Usuario,
)
from app.migrate import run_migrations
from app.routes import auth_router, catalogo_router, dashboard_router, orden_router
from app.seed import seed_admin_user, seed_catalogos, seed_estados_logisticos
from app.services.transito_service import seed_config_transito

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("tracking_sena")

BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

SECRET_KEY_DE_FABRICA = Settings.model_fields["secret_key"].default


def inicializar_base_de_datos() -> None:
    """Crea tablas, migra columnas y carga datos semilla."""
    Base.metadata.create_all(bind=database.engine)
    run_migrations()
    db = database.SessionLocal()
    try:
        seed_estados_logisticos(db)  # antes de seed_config_transito: FK hacia estado_logistico
        seed_catalogos(db)
        seed_config_transito(db)
        seed_admin_user(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.secret_key == SECRET_KEY_DE_FABRICA:
        logger.warning(
            "SECRET_KEY es el valor por defecto: cualquiera podría firmar sesiones válidas. "
            "Define SECRET_KEY en .env antes de exponer la app."
        )
    inicializar_base_de_datos()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Tracking Logístico OC Empresariales",
    description=(
        "API REST para trazabilidad de órdenes de compra "
        "desde proveedor hasta tienda física."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(orden_router)
app.include_router(catalogo_router)
app.include_router(dashboard_router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Evita filtrar tracebacks internos; deja registro en el log del servidor."""
    logger.exception("Error no controlado en %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor."},
    )


@app.get("/api/health")
def health_check():
    """Estado del servicio. Responde 503 si la base de datos no contesta."""
    try:
        with database.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Chequeo de salud: la base de datos no responde")
        return JSONResponse(
            status_code=503,
            content={"status": "error", "service": "tracking-logistico-oc", "database": "sin conexión"},
        )
    return {
        "status": "ok",
        "service": "tracking-logistico-oc",
        "database": "conectada",
    }


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
