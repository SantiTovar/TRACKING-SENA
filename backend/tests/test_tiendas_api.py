"""Pruebas de la API de tiendas y del formulario web de escaneo (AA5-EV03)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import database, rate_limit
from app.config import settings
from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def cliente(monkeypatch):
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
        r = c.post(
            "/api/auth/login",
            json={"username": settings.admin_username, "password": settings.admin_password},
        )
        assert r.status_code == 200
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _crear(cliente, codigo="TX01"):
    r = cliente.post(
        "/api/catalogos/tiendas",
        json={
            "codigo": codigo,
            "nombre": "Tienda Andino",
            "ciudad": "Bogotá",
            "direccion": "Cra 11 # 82-71",
        },
    )
    assert r.status_code == 201
    return r.json()


def test_consultar_tienda_por_id(cliente):
    t = _crear(cliente)
    r = cliente.get(f"/api/catalogos/tiendas/{t['id']}")
    assert r.status_code == 200 and r.json()["codigo"] == "TX01"


def test_consultar_tienda_inexistente_devuelve_404(cliente):
    assert cliente.get("/api/catalogos/tiendas/99999").status_code == 404


def test_actualizar_tienda_solo_campos_enviados(cliente):
    t = _crear(cliente)
    r = cliente.put(f"/api/catalogos/tiendas/{t['id']}", json={"ciudad": "Medellín"})
    assert r.status_code == 200
    assert r.json()["ciudad"] == "Medellín" and r.json()["nombre"] == "Tienda Andino"


def test_actualizar_tienda_con_ciudad_corta_devuelve_422(cliente):
    t = _crear(cliente)
    assert cliente.put(f"/api/catalogos/tiendas/{t['id']}", json={"ciudad": "B"}).status_code == 422


def test_eliminar_tienda_es_logico(cliente):
    t = _crear(cliente)
    assert cliente.delete(f"/api/catalogos/tiendas/{t['id']}").status_code == 204
    assert cliente.get(f"/api/catalogos/tiendas/{t['id']}").status_code == 404
    codigos = [x["codigo"] for x in cliente.get("/api/catalogos/tiendas").json()]
    assert "TX01" not in codigos


def test_rutas_de_tiendas_exigen_sesion(cliente):
    cliente.post("/api/auth/logout")
    assert cliente.get("/api/catalogos/tiendas/1").status_code == 401


def test_formulario_web_de_escaneo_responde(cliente):
    r = cliente.get("/web/escaneo")
    assert r.status_code == 200 and "<form" in r.text.lower()


def test_formulario_web_de_escaneo_sin_sesion_redirige_al_login(cliente):
    cliente.post("/api/auth/logout")
    cliente.cookies.clear()
    r = cliente.get("/web/escaneo", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/login.html?next=/web/escaneo"


def test_escaneo_web_sin_sesion_no_avanza_la_oc(cliente):
    oc = {"numero_oc": "OC-WEB-001", "tienda_id": 1, "proveedor_id": 1}
    assert cliente.post("/api/ordenes", json=oc).status_code == 201
    cliente.post("/api/auth/logout")
    cliente.cookies.clear()
    r = cliente.post("/web/escaneo", data={"numero_oc": "OC-WEB-001"}, follow_redirects=False)
    assert r.status_code == 303
    login = cliente.post(
        "/api/auth/login",
        json={"username": settings.admin_username, "password": settings.admin_password},
    )
    assert login.status_code == 200
    assert cliente.get("/api/ordenes/numero/OC-WEB-001").json()["estado_actual"] == "CREACION"


def test_escaneo_web_con_sesion_avanza_y_registra_el_usuario(cliente):
    oc = {"numero_oc": "OC-WEB-002", "tienda_id": 1, "proveedor_id": 1}
    assert cliente.post("/api/ordenes", json=oc).status_code == 201
    r = cliente.post("/web/escaneo", data={"numero_oc": "OC-WEB-002", "punto_escaneo": "CEDI"})
    assert r.status_code == 200 and "avanzó" in r.text
    orden = cliente.get("/api/ordenes/numero/OC-WEB-002").json()
    assert orden["estado_actual"] == "CEDI_ORIGEN"
    assert orden["historial"][-1]["usuario"] == settings.admin_username
