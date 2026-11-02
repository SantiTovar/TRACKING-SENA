"""Pruebas del servicio web de registro e inicio de sesión (AA5-EV01)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import database, rate_limit
from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def cliente(monkeypatch):
    """Cliente de pruebas con base SQLite en memoria (no toca PostgreSQL)."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    sesion = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sesion)
    rate_limit.resetear_todo()

    def override_get_db():
        db = sesion()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


CREDENCIALES = {"username": "andres", "password": "Clave12345"}


class TestRegistro:
    def test_registro_exitoso(self, cliente):
        r = cliente.post("/api/acceso/registro", json=CREDENCIALES)
        assert r.status_code == 201
        assert r.json()["mensaje"] == "Usuario registrado correctamente"

    def test_registro_duplicado_devuelve_409(self, cliente):
        cliente.post("/api/acceso/registro", json=CREDENCIALES)
        r = cliente.post("/api/acceso/registro", json=CREDENCIALES)
        assert r.status_code == 409

    def test_contrasena_corta_es_rechazada(self, cliente):
        r = cliente.post("/api/acceso/registro", json={"username": "ana", "password": "123"})
        assert r.status_code == 422

    def test_usuario_con_caracteres_invalidos_es_rechazado(self, cliente):
        r = cliente.post(
            "/api/acceso/registro", json={"username": "a b;--", "password": "Clave12345"}
        )
        assert r.status_code == 422


class TestLogin:
    def test_login_correcto(self, cliente):
        cliente.post("/api/acceso/registro", json=CREDENCIALES)
        r = cliente.post("/api/acceso/login", json=CREDENCIALES)
        assert r.status_code == 200
        assert r.json()["mensaje"] == "Autenticación satisfactoria"

    def test_contrasena_incorrecta_devuelve_error(self, cliente):
        cliente.post("/api/acceso/registro", json=CREDENCIALES)
        r = cliente.post(
            "/api/acceso/login", json={"username": "andres", "password": "otra-clave"}
        )
        assert r.status_code == 401
        assert r.json()["detail"] == "Error en la autenticación"

    def test_usuario_inexistente_devuelve_error(self, cliente):
        r = cliente.post(
            "/api/acceso/login", json={"username": "nadie", "password": "Clave12345"}
        )
        assert r.status_code == 401

    def test_el_usuario_no_distingue_mayusculas(self, cliente):
        cliente.post("/api/acceso/registro", json=CREDENCIALES)
        r = cliente.post(
            "/api/acceso/login", json={"username": "ANDRES", "password": "Clave12345"}
        )
        assert r.status_code == 200

    def test_bloqueo_tras_cinco_intentos_fallidos(self, cliente):
        cliente.post("/api/acceso/registro", json=CREDENCIALES)
        malo = {"username": "andres", "password": "incorrecta"}
        for _ in range(5):
            assert cliente.post("/api/acceso/login", json=malo).status_code == 401
        assert cliente.post("/api/acceso/login", json=malo).status_code == 429


class TestSeparacionDelPanel:
    def test_cuenta_registrada_no_accede_al_panel(self, cliente):
        """Registrarse por la API pública no da acceso a las rutas protegidas."""
        cliente.post("/api/acceso/registro", json=CREDENCIALES)
        cliente.post("/api/acceso/login", json=CREDENCIALES)
        assert cliente.get("/api/catalogos/proveedores").status_code == 401
        r = cliente.post("/api/auth/login", json=CREDENCIALES)
        assert r.status_code == 401
