"""Configuración compartida de pytest: cliente de pruebas con BD en memoria."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import database, rate_limit
from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.proveedor import Proveedor
from app.models.tienda import Tienda

SQLITE_URL = "sqlite://"


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine(
        SQLITE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _habilitar_fk_sqlite(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    testing_session = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", testing_session)

    rate_limit.resetear_todo()

    db = testing_session()
    db.add_all(
        [
            Tienda(
                codigo="T001",
                nombre="Tienda Test",
                ciudad="Bogotá",
                direccion="Calle 1",
            ),
            Proveedor(
                codigo="P001",
                nombre="Proveedor Test",
                pais="Colombia",
            ),
        ]
    )
    db.commit()
    db.close()

    def override_get_db():
        session = testing_session()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        login = test_client.post(
            "/api/auth/login",
            json={"username": settings.admin_username, "password": settings.admin_password},
        )
        assert login.status_code == 200, login.text
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
