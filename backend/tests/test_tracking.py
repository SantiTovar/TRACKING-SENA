"""Pruebas unitarias del flujo de estados logísticos."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import database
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
    TestingSession = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    # El evento de startup de la app usa app.database.engine/SessionLocal
    # directamente: sin este parche, las pruebas intentarían conectarse a la
    # base de datos real definida en DATABASE_URL (p. ej. PostgreSQL).
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", TestingSession)

    db = TestingSession()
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

    from app.services.transito_service import seed_config_transito

    db_seed = TestingSession()
    seed_config_transito(db_seed)
    db_seed.close()

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _crear_oc(client: TestClient, numero: str = "OC-TEST-001") -> dict:
    payload = {
        "numero_oc": numero,
        "fecha_creacion": str(date.today()),
        "tienda_id": 1,
        "proveedor_id": 1,
        "observaciones": "OC de prueba",
    }
    response = client.post("/api/ordenes", json=payload)
    assert response.status_code == 201
    return response.json()


class TestCreacionOrden:
    def test_crear_orden_inicia_en_creacion(self, client):
        data = _crear_oc(client)
        assert data["numero_oc"] == "OC-TEST-001"
        assert data["estado_actual"] == "CREACION"
        assert len(data["historial"]) == 1
        assert data["historial"][0]["estado"] == "CREACION"
        assert data["dias_transito_estimado"] is not None
        assert data["fecha_entrega_estimada"] is not None

    def test_no_permite_duplicar_numero_oc(self, client):
        _crear_oc(client, "OC-DUP-001")
        payload = {
            "numero_oc": "OC-DUP-001",
            "tienda_id": 1,
            "proveedor_id": 1,
        }
        response = client.post("/api/ordenes", json=payload)
        assert response.status_code == 409


class TestTransicionEstados:
    def test_avance_secuencial_completo(self, client):
        orden = _crear_oc(client, "OC-FLOW-001")
        orden_id = orden["id"]

        estados_esperados = [
            "CEDI_ORIGEN",
            "TRANSPORTE_INTERNACIONAL",
            "TRANSPORTE_CEDI_NACIONAL",
            "PROCESAMIENTO_CEDI",
            "TRANSPORTE_FINAL",
        ]

        for estado in estados_esperados:
            response = client.patch(
                f"/api/ordenes/{orden_id}/avanzar",
                json={"observaciones": f"Llegó a {estado}", "usuario": "tester"},
            )
            assert response.status_code == 200, response.text
            data = response.json()
            assert data["estado_actual"] == estado

        assert len(data["historial"]) == 6

    def test_no_avanza_mas_alla_del_ultimo_estado(self, client):
        orden = _crear_oc(client, "OC-FINAL-001")
        orden_id = orden["id"]

        for _ in range(5):
            client.patch(
                f"/api/ordenes/{orden_id}/avanzar",
                json={"observaciones": "Avance"},
            )

        response = client.patch(
            f"/api/ordenes/{orden_id}/avanzar",
            json={"observaciones": "Intento extra"},
        )
        assert response.status_code == 400
        assert "último hito" in response.json()["detail"].lower()

    def test_historial_registra_cada_hito(self, client):
        orden = _crear_oc(client, "OC-HIST-001")
        orden_id = orden["id"]

        client.patch(
            f"/api/ordenes/{orden_id}/avanzar",
            json={"observaciones": "Despachado desde origen"},
        )

        response = client.get(f"/api/ordenes/{orden_id}")
        historial = response.json()["historial"]
        assert len(historial) == 2
        assert historial[0]["estado"] == "CREACION"
        assert historial[1]["estado"] == "CEDI_ORIGEN"


class TestTimeline:
    def test_timeline_marca_estado_activo(self, client):
        orden = _crear_oc(client, "OC-TL-001")
        client.patch(f"/api/ordenes/{orden['id']}/avanzar", json={})
        client.patch(f"/api/ordenes/{orden['id']}/avanzar", json={})

        response = client.get("/api/ordenes/numero/OC-TL-001/timeline")
        assert response.status_code == 200
        timeline = response.json()

        assert timeline["estado_actual"] == "TRANSPORTE_INTERNACIONAL"
        hitos = timeline["hitos"]
        assert hitos[0]["estado_visual"] == "completado"
        assert hitos[1]["estado_visual"] == "completado"
        assert hitos[2]["estado_visual"] == "activo"
        assert hitos[3]["estado_visual"] == "pendiente"

    def test_timeline_oc_inexistente_retorna_404(self, client):
        response = client.get("/api/ordenes/numero/NO-EXISTE/timeline")
        assert response.status_code == 404


class TestEscaneo:
    def test_escaneo_avanza_estado(self, client):
        orden = _crear_oc(client, "OC-SCAN-001")
        response = client.post(
            "/api/ordenes/escaneo",
            json={"numero_oc": "OC-SCAN-001", "punto_escaneo": "CEDI-ORIGEN"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["estado_anterior"] == "CREACION"
        assert data["estado_actual"] == "CEDI_ORIGEN"


class TestCatalogos:
    def test_crear_tienda(self, client):
        response = client.post(
            "/api/catalogos/tiendas",
            json={
                "codigo": "T999",
                "nombre": "Tienda Nueva",
                "ciudad": "Barranquilla",
                "direccion": "Calle 1",
            },
        )
        assert response.status_code == 201
        assert response.json()["codigo"] == "T999"

class TestDashboard:
    def test_dashboard_resumen(self, client):
        _crear_oc(client, "OC-DASH-001")
        response = client.get("/api/dashboard/resumen")
        assert response.status_code == 200
        data = response.json()
        assert data["total_ordenes"] >= 1

    def test_crear_agrupacion(self, client):
        response = client.post(
            "/api/dashboard/agrupaciones",
            json={"codigo": "EMB-TEST", "nombre": "Embarque Test"},
        )
        assert response.status_code == 201

    def test_plantilla_excel(self, client):
        response = client.get("/api/dashboard/plantilla-excel")
        assert response.status_code == 200
        assert "spreadsheetml" in response.headers["content-type"]

    def test_carga_excel(self, client):
        from app.services.excel_import_service import generar_plantilla_excel

        content = generar_plantilla_excel()
        response = client.post(
            "/api/dashboard/carga-excel",
            files={"archivo": ("test.xlsx", content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert response.status_code == 200
        assert response.json()["creadas"] >= 1
