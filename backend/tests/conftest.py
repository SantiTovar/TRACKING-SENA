"""Configuración compartida de pytest: pruebas contra PostgreSQL (docs/decisiones/ADR-001).

Las pruebas usan una base exclusiva (TEST_DATABASE_URL, p. ej. tracking_sena_test).
Cada prueba arranca con todas las tablas vacías, así que nunca deben apuntar a la
base de la aplicación: por eso hay una verificación antes de conectarse.
"""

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


def _url_base_de_pruebas() -> str:
    if not settings.test_database_url:
        pytest.exit(
            "Falta TEST_DATABASE_URL en .env (ver docs/entorno/instalacion_postgresql_windows.md).",
            returncode=2,
        )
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
    engine = create_engine(_url_base_de_pruebas(), pool_pre_ping=True)
    # Esquema limpio al inicio de la sesión, por si una corrida anterior quedó a medias.
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def client(engine_pruebas, monkeypatch):
    # Tablas vacías y secuencias reiniciadas: los IDs vuelven a empezar en 1 en cada prueba.
    tablas = ", ".join(tabla.name for tabla in Base.metadata.sorted_tables)
    with engine_pruebas.begin() as conn:
        conn.execute(text(f"TRUNCATE {tablas} RESTART IDENTITY CASCADE"))

    TestingSession = sessionmaker(bind=engine_pruebas)

    # El lifespan de la app usa app.database.engine/SessionLocal directamente:
    # se reemplazan para que cree y siembre las tablas en la base de pruebas.
    monkeypatch.setattr(database, "engine", engine_pruebas)
    monkeypatch.setattr(database, "SessionLocal", TestingSession)

    # El limitador de intentos de login vive en memoria a nivel de módulo; sin este
    # reset, una prueba que agota el límite bloquearía el login de la siguiente.
    rate_limit.resetear_todo()

    db = TestingSession()
    db.add_all(
        [
            Tienda(codigo="T001", nombre="Tienda Test", ciudad="Bogotá", direccion="Calle 1"),
            Proveedor(codigo="P001", nombre="Proveedor Test", pais="Colombia"),
        ]
    )
    db.commit()
    db.close()

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        # El lifespan ya sembró el usuario admin (settings.admin_*): se inicia
        # sesión una vez y la cookie queda activa para toda la prueba.
        login = test_client.post(
            "/api/auth/login",
            json={"username": settings.admin_username, "password": settings.admin_password},
        )
        assert login.status_code == 200, login.text
        yield test_client
    app.dependency_overrides.clear()
