"""Punto de entrada de la aplicación FastAPI."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app import database
from app.config import Settings, settings
from app.database import Base
from app.datos_demo import cargar_datos_demo
from app.migrate import run_migrations
from app.models import (  # noqa: F401 (se importan para registrar las tablas)
    Agrupacion,
    ConfigTransito,
    CuentaServicio,
    EstadoLogistico,
    HistorialTracking,
    OrdenCompra,
    Proveedor,
    Tienda,
    Usuario,
)
from app.routes import (
    acceso_router,
    auth_router,
    catalogo_router,
    dashboard_router,
    escaneo_web_router,
    orden_router,
)
from app.seed import (
    seed_admin_user,
    seed_catalogos,
    seed_cuentas_demo,
    seed_estados_logisticos,
)
from app.services.transito_service import seed_config_transito
from app.validation_messages import traducir_errores

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("tracking_sena")

BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

SECRET_KEY_DE_FABRICA = Settings.model_fields["secret_key"].default


def inicializar_base_de_datos() -> None:
    """Crea tablas, aplica migraciones y siembra catálogos, cuentas y datos de demo."""
    Base.metadata.create_all(bind=database.engine)
    run_migrations()
    db = database.SessionLocal()
    try:
        seed_estados_logisticos(db)  # antes de config_transito: tiene FK hacia los estados
        seed_catalogos(db)
        seed_config_transito(db)
        seed_admin_user(db)
        seed_cuentas_demo(db)
        if settings.cargar_datos_demo:
            cargar_datos_demo(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Se ejecuta una vez al arrancar el servidor (reemplaza a on_event, deprecado)."""
    if settings.secret_key == SECRET_KEY_DE_FABRICA:
        logger.warning(
            "SECRET_KEY tiene el valor por defecto: cualquiera podría firmar sesiones "
            "válidas. Define SECRET_KEY en las variables de entorno."
        )
    inicializar_base_de_datos()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Tracking Logístico OC",
    description="API REST para seguimiento de órdenes de compra.",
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
app.include_router(acceso_router)  # AA5-EV01: registro e inicio de sesión
app.include_router(escaneo_web_router)  # formulario web /web/escaneo


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Responde 422 con los errores de validación traducidos a español."""
    return JSONResponse(
        status_code=422,
        content={"detail": traducir_errores(exc.errors())},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Captura errores no controlados, los registra en el log y responde 500 genérico."""
    logger.exception("Error en %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor."},
    )


@app.get("/api/health")
def health_check():
    """Estado del servicio: verifica de verdad la conexión y responde 503 si la base no contesta."""
    try:
        with database.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Chequeo de salud: la base de datos no responde")
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "service": "tracking-logistico-oc",
                "database": "sin conexión",
            },
        )
    return {"status": "ok", "service": "tracking-logistico-oc", "database": "conectada"}


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
