"""Configuración compartida de pytest: pruebas contra PostgreSQL.

Las pruebas usan una base exclusiva (``TEST_DATABASE_URL``, por ejemplo
``tracking_sena_test``), con el mismo motor que producción. Antes de cada
prueba se vacían todas las tablas, así que nunca deben apuntar a la base de la
aplicación: por eso se verifica el nombre de la base antes de conectarse.
"""

from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app import database, rate_limit
from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.proveedor import Proveedor
from app.models.tienda import Tienda
from app.models.usuario import ROL_USUARIO, Usuario
from app.security import hash_password

# Cuenta de solo consulta que crean las pruebas de roles.
USUARIO_CONSULTA = {"username": "consulta-test", "password": "ConsultaTest2026"}


def _url_base_de_pruebas() -> str:
    """Devuelve TEST_DATABASE_URL o detiene pytest si no es una base de pruebas."""
    if not settings.test_database_url:
        pytest.exit("Falta TEST_DATABASE_URL en el archivo .env.", returncode=2)
    url = make_url(settings.test_database_url)
    misma_que_la_app = url.database == make_url(settings.database_url).database
    if not (url.database or "").endswith("_test") or misma_que_la_app:
        pytest.exit(
            "TEST_DATABASE_URL debe apuntar a una base propia que termine en '_test': "
            "las pruebas vacían todas las tablas.",
            returncode=2,
        )
    return settings.test_database_url


@pytest.fixture(scope="session")
def engine_pruebas():
    """Motor de la base de pruebas, con el esquema recreado una vez por corrida."""
    engine = create_engine(_url_base_de_pruebas(), pool_pre_ping=True)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def cliente_app(engine_pruebas, monkeypatch):
    """Fábrica de clientes de prueba sobre una base vacía.

    Uso: ``with cliente_app(iniciar_sesion=True, catalogo_de_prueba=True) as c:``
    """
    tablas = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with engine_pruebas.begin() as conn:
        conn.execute(text(f"TRUNCATE {tablas} RESTART IDENTITY CASCADE"))

    sesion = sessionmaker(bind=engine_pruebas)
    # El arranque de la app usa app.database.engine/SessionLocal: se apuntan a
    # la base de pruebas para que cree y siembre las tablas allí.
    monkeypatch.setattr(database, "engine", engine_pruebas)
    monkeypatch.setattr(database, "SessionLocal", sesion)
    # Las pruebas cuentan órdenes y usuarios: sin datos ni cuentas de demostración,
    # sin importar lo que diga el .env de quien las ejecute.
    monkeypatch.setattr(settings, "cargar_datos_demo", False)
    for variable in ("coordinador_password", "consulta_password", "gerencia_password"):
        monkeypatch.setattr(settings, variable, None)
    rate_limit.resetear_todo()

    def override_get_db():
        db = sesion()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    @contextmanager
    def crear(iniciar_sesion: bool = True, catalogo_de_prueba: bool = True):
        if catalogo_de_prueba:
            db = sesion()
            db.add_all([
                Tienda(codigo="T001", nombre="Tienda Test", ciudad="Bogotá", direccion="Calle 1"),
                Proveedor(codigo="P001", nombre="Proveedor Test", pais="Colombia"),
            ])
            db.commit()
            db.close()
        with TestClient(app) as c:
            if iniciar_sesion:
                r = c.post(
                    "/api/auth/login",
                    json={"username": settings.admin_username, "password": settings.admin_password},
                )
                assert r.status_code == 200, r.text
            yield c

    yield crear
    app.dependency_overrides.clear()


@pytest.fixture()
def client(cliente_app):
    """Cliente con sesión de administrador y una tienda y un proveedor de prueba."""
    with cliente_app() as c:
        yield c


@pytest.fixture()
def crear_usuario_consulta():
    """Crea en la base de pruebas una cuenta con rol "usuario" (solo consulta)."""
    def crear():
        db = database.SessionLocal()
        try:
            db.add(Usuario(
                username=USUARIO_CONSULTA["username"],
                nombre_completo="Consulta de prueba",
                password_hash=hash_password(USUARIO_CONSULTA["password"]),
                rol=ROL_USUARIO,
            ))
            db.commit()
        finally:
            db.close()
        return USUARIO_CONSULTA
    return crear
