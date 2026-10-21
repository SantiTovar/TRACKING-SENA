"""Pruebas unitarias del flujo de estados logísticos."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import database
from app import rate_limit
from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.orden_compra import OrdenCompra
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

    TestingSession = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    # El lifespan de la app usa app.database.engine/SessionLocal
    # directamente: sin este parche, las pruebas intentarían conectarse a la
    # base de datos real definida en DATABASE_URL (p. ej. PostgreSQL).
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", TestingSession)

    # El limitador de intentos de login vive en memoria a nivel de módulo y
    # no se reinicia solo entre tests; sin este reset, un test que agota el
    # límite deja bloqueado el login del siguiente test.
    rate_limit.resetear_todo()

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

    # seed_config_transito ya se ejecuta dentro del lifespan (más abajo, al
    # crear el TestClient) en el orden correcto: después de sembrar
    # estado_logistico, del cual config_transito depende por FK.

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        # El lifespan ya sembró el usuario admin (settings.admin_*);
        # se inicia sesión una vez y la cookie queda activa para todo el test.
        login = test_client.post(
            "/api/auth/login",
            json={"username": settings.admin_username, "password": settings.admin_password},
        )
        assert login.status_code == 200, login.text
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


class TestAutenticacion:
    def test_login_incorrecto_devuelve_401(self, client):
        response = client.post(
            "/api/auth/login",
            json={"username": settings.admin_username, "password": "clave-incorrecta"},
        )
        assert response.status_code == 401

    def test_endpoint_protegido_sin_sesion_devuelve_401(self, client):
        client.post("/api/auth/logout")
        response = client.get("/api/ordenes")
        assert response.status_code == 401

    def test_timeline_publica_no_requiere_sesion(self, client):
        _crear_oc(client, "OC-PUB-001")
        client.post("/api/auth/logout")
        response = client.get("/api/ordenes/numero/OC-PUB-001/timeline")
        assert response.status_code == 200

    def test_me_devuelve_usuario_autenticado(self, client):
        response = client.get("/api/auth/me")
        assert response.status_code == 200
        assert response.json()["username"] == settings.admin_username


class TestCambioPassword:
    def test_cambiar_password_correcto_permite_login_con_la_nueva(self, client):
        response = client.post(
            "/api/auth/cambiar-password",
            json={
                "password_actual": settings.admin_password,
                "password_nueva": "nueva-clave-123",
            },
        )
        assert response.status_code == 200

        client.post("/api/auth/logout")
        login = client.post(
            "/api/auth/login",
            json={"username": settings.admin_username, "password": "nueva-clave-123"},
        )
        assert login.status_code == 200

    def test_cambiar_password_con_actual_incorrecta_devuelve_401(self, client):
        response = client.post(
            "/api/auth/cambiar-password",
            json={"password_actual": "no-es-esta", "password_nueva": "otra-clave-123"},
        )
        assert response.status_code == 401


class TestRateLimitLogin:
    def test_bloquea_tras_varios_intentos_fallidos(self, client):
        for _ in range(5):
            response = client.post(
                "/api/auth/login",
                json={"username": settings.admin_username, "password": "mal"},
            )
            assert response.status_code == 401

        response = client.post(
            "/api/auth/login",
            json={"username": settings.admin_username, "password": "mal"},
        )
        assert response.status_code == 429


class TestLimitesExcel:
    def test_rechaza_archivo_que_excede_tamano_maximo(self, client, monkeypatch):
        from app.services import excel_import_service

        monkeypatch.setattr(excel_import_service, "MAX_BYTES_EXCEL", 10)
        contenido = excel_import_service.generar_plantilla_excel()
        response = client.post(
            "/api/dashboard/carga-excel",
            files={
                "archivo": (
                    "test.xlsx",
                    contenido,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
        )
        assert response.status_code == 400
        assert "tamaño" in response.json()["detail"].lower()

    def test_rechaza_archivo_con_demasiadas_filas(self, client, monkeypatch):
        import io

        from openpyxl import Workbook

        from app.services import excel_import_service

        monkeypatch.setattr(excel_import_service, "MAX_FILAS_EXCEL", 3)

        wb = Workbook()
        ws = wb.active
        ws.append(["numero_oc", "proveedor_codigo", "tienda_codigo"])
        for i in range(5):
            ws.append([f"OC-LIM-{i}", "P001", "T001"])
        buffer = io.BytesIO()
        wb.save(buffer)

        response = client.post(
            "/api/dashboard/carga-excel",
            files={
                "archivo": (
                    "test.xlsx",
                    buffer.getvalue(),
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
        )
        assert response.status_code == 400
        assert "filas" in response.json()["detail"].lower()


class TestIntegridadReferencialEstados:
    def test_fk_estado_logistico_rechaza_codigo_invalido(self, client):
        """orden_compra.estado_actual referencia estado_logistico.codigo (init.sql);
        esta prueba confirma que la FK también se aplica a nivel de base de datos,
        no solo por validación de la capa de servicio."""
        from sqlalchemy.exc import IntegrityError

        db = database.SessionLocal()
        try:
            db.add(
                OrdenCompra(
                    numero_oc="OC-FK-TEST",
                    fecha_creacion=date.today(),
                    tienda_id=1,
                    proveedor_id=1,
                    estado_actual="CODIGO_QUE_NO_EXISTE",
                )
            )
            with pytest.raises(IntegrityError):
                db.commit()
        finally:
            db.rollback()
            db.close()


def _subir_excel(client: TestClient, filas: list[list]) -> "httpx.Response":
    import io

    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    for fila in filas:
        ws.append(fila)
    buffer = io.BytesIO()
    wb.save(buffer)
    return client.post(
        "/api/dashboard/carga-excel",
        files={
            "archivo": (
                "lote.xlsx",
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )


class TestRegresiones:
    """Bugs encontrados en la revisión de arquitectura; cada prueba evita que vuelvan."""

    def test_duplicado_en_minusculas_devuelve_409_y_no_500(self, client):
        _crear_oc(client, "OC-CASE-001")
        response = client.post(
            "/api/ordenes",
            json={"numero_oc": "oc-case-001", "tienda_id": 1, "proveedor_id": 1},
        )
        assert response.status_code == 409

    def test_fila_duplicada_en_excel_no_tumba_el_lote(self, client):
        response = _subir_excel(
            client,
            [
                ["numero_oc", "proveedor_codigo", "tienda_codigo"],
                ["OC-LOTE-1", "P001", "T001"],
                ["oc-lote-1", "P001", "T001"],  # duplicada (otra capitalización)
                ["OC-LOTE-2", "P001", "T001"],
            ],
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["creadas"] == 2
        assert len(data["errores"]) == 1 and "Fila 3" in data["errores"][0]

    def test_excel_sin_columna_proveedor_lo_reporta_como_faltante(self, client):
        response = _subir_excel(client, [["numero_oc", "tienda_codigo"], ["OC-SINPROV-1", "T001"]])
        assert response.status_code == 200
        assert "obligatorios" in response.json()["errores"][0]

    def test_historial_registra_al_usuario_de_la_sesion(self, client):
        orden = _crear_oc(client, "OC-AUD-001")
        response = client.patch(
            f"/api/ordenes/{orden['id']}/avanzar",
            json={"observaciones": "x", "usuario": "gerente_general"},  # se ignora
        )
        usuarios = {h["usuario"] for h in response.json()["historial"]}
        assert usuarios == {settings.admin_username}

    def test_timeline_publico_no_expone_usuarios_internos(self, client):
        _crear_oc(client, "OC-PRIV-001")
        client.post("/api/auth/logout")
        historial = client.get("/api/ordenes/numero/OC-PRIV-001/timeline").json()["historial"]
        assert all(h["usuario"] is None for h in historial)

    def test_config_transito_sale_en_orden_del_flujo(self, client):
        codigos = [c["estado_codigo"] for c in client.get("/api/catalogos/config-transito").json()]
        assert codigos[0] == "CREACION" and codigos[-1] == "TRANSPORTE_FINAL"


class TestSemaforo:
    """Regla única de semáforo/avance que consumen las tres pantallas."""

    HOY = date(2026, 10, 21)

    def test_reglas_de_semaforo(self):
        from datetime import timedelta

        from app.services.semaforo import calcular_semaforo

        assert calcular_semaforo("TRANSPORTE_FINAL", self.HOY - timedelta(days=9), self.HOY) == "entregado"
        assert calcular_semaforo("CEDI_ORIGEN", self.HOY - timedelta(days=1), self.HOY) == "retrasado"
        assert calcular_semaforo("CEDI_ORIGEN", self.HOY, self.HOY) == "riesgo"
        assert calcular_semaforo("CEDI_ORIGEN", self.HOY + timedelta(days=2), self.HOY) == "riesgo"
        assert calcular_semaforo("CEDI_ORIGEN", self.HOY + timedelta(days=3), self.HOY) == "proceso"
        assert calcular_semaforo("CREACION", None, self.HOY) == "proceso"

    def test_porcentaje_avance(self):
        from app.services.semaforo import porcentaje_avance

        assert porcentaje_avance("CREACION") == 0
        assert porcentaje_avance("TRANSPORTE_INTERNACIONAL") == 40
        assert porcentaje_avance("TRANSPORTE_FINAL") == 100

    def test_listado_y_dashboard_incluyen_semaforo(self, client):
        _crear_oc(client, "OC-SEM-001")
        orden = client.get("/api/ordenes").json()[0]
        assert orden["semaforo"] == "proceso" and orden["progreso"] == 0
        dash = client.get("/api/dashboard/resumen").json()
        assert dash["agrupaciones"][0]["ordenes"][0]["semaforo"] == "proceso"


class TestHealth:
    def test_health_verifica_la_base_de_datos(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["database"] == "conectada"
