"""Pruebas de roles, reglas de negocio en el backend, correcciones y datos de demo."""

import io
from datetime import date, timedelta

import pytest
from openpyxl import Workbook
from sqlalchemy.exc import IntegrityError

from app import database
from app.config import hoy, settings
from app.datos_demo import ORDENES_DEMO, cargar_datos_demo
from app.models.orden_compra import OrdenCompra
from app.models.usuario import ROL_ADMINISTRADOR, ROL_USUARIO, Usuario
from app.seed import seed_cuentas_demo
from app.services.semaforo import calcular_urgencia, porcentaje_avance

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _crear_oc(client, numero="OC-ROL-001", **extra):
    datos = {"numero_oc": numero, "tienda_id": 1, "proveedor_id": 1, **extra}
    r = client.post("/api/ordenes", json=datos)
    assert r.status_code == 201, r.text
    return r.json()


def _avanzar(client, orden_id, veces):
    for _ in range(veces):
        r = client.patch(f"/api/ordenes/{orden_id}/avanzar", json={})
        assert r.status_code == 200, r.text
    return r.json()


def _excel(filas):
    wb = Workbook()
    ws = wb.active
    for fila in filas:
        ws.append(fila)
    buffer = io.BytesIO()
    wb.save(buffer)
    return {"archivo": ("lote.xlsx", buffer.getvalue(), XLSX_MIME)}


@pytest.fixture()
def consulta(client, crear_usuario_consulta):
    """El mismo cliente, con una OC creada por el admin y la sesión de un usuario de consulta."""
    orden = _crear_oc(client, "OC-CONSULTA-1")
    credenciales = crear_usuario_consulta()
    client.post("/api/auth/logout")
    r = client.post("/api/auth/login", json=credenciales)
    assert r.status_code == 200, r.text
    client.orden = orden
    return client


class TestRoles:
    def test_me_informa_el_rol(self, client):
        assert client.get("/api/auth/me").json()["rol"] == ROL_ADMINISTRADOR

    def test_usuario_de_consulta_ve_su_rol(self, consulta):
        assert consulta.get("/api/auth/me").json()["rol"] == ROL_USUARIO

    @pytest.mark.parametrize("ruta", [
        "/api/ordenes",
        "/api/dashboard/resumen",
        "/api/dashboard/agrupaciones",
        "/api/catalogos/tiendas",
        "/api/catalogos/proveedores",
        "/api/catalogos/config-transito",
        "/api/ordenes/numero/OC-CONSULTA-1",
    ])
    def test_usuario_de_consulta_puede_consultar(self, consulta, ruta):
        assert consulta.get(ruta).status_code == 200

    @pytest.mark.parametrize("metodo, ruta, cuerpo", [
        ("post", "/api/ordenes", {"numero_oc": "OC-NO-1", "tienda_id": 1, "proveedor_id": 1}),
        ("post", "/api/ordenes/escaneo", {"numero_oc": "OC-CONSULTA-1"}),
        ("patch", "/api/ordenes/1/avanzar", {}),
        ("post", "/api/catalogos/tiendas", {"codigo": "T9", "nombre": "Nueva", "ciudad": "Cali"}),
        ("put", "/api/catalogos/tiendas/1", {"nombre": "Cambio"}),
        ("delete", "/api/catalogos/tiendas/1", None),
        ("post", "/api/catalogos/proveedores",
         {"codigo": "P9", "nombre": "Nuevo", "pais": "Chile"}),
        ("put", "/api/catalogos/proveedores/1", {"nombre": "Cambio"}),
        ("delete", "/api/catalogos/proveedores/1", None),
        ("patch", "/api/catalogos/config-transito",
         [{"estado_codigo": "CREACION", "dias_estimados": 9}]),
        ("post", "/api/dashboard/agrupaciones", {"codigo": "EMB-X", "nombre": "Embarque"}),
    ])
    def test_usuario_de_consulta_no_puede_modificar(self, consulta, metodo, ruta, cuerpo):
        kwargs = {"json": cuerpo} if cuerpo is not None else {}
        r = getattr(consulta, metodo)(ruta, **kwargs)
        assert r.status_code == 403
        assert "solo permite consultar" in r.json()["detail"]

    def test_usuario_de_consulta_no_puede_cargar_excel(self, consulta):
        r = consulta.post("/api/dashboard/carga-excel", files=_excel([["numero_oc"], ["OC-X"]]))
        assert r.status_code == 403

    def test_los_intentos_bloqueados_no_cambian_la_oc(self, consulta):
        consulta.post("/api/ordenes/escaneo", json={"numero_oc": "OC-CONSULTA-1"})
        orden = consulta.get("/api/ordenes/numero/OC-CONSULTA-1").json()
        assert orden["estado_actual"] == "CREACION"

    def test_escaneo_web_bloqueado_para_consulta(self, consulta):
        pagina = consulta.get("/web/escaneo")
        assert pagina.status_code == 200
        assert "solo permite consultar" in pagina.text
        assert "<form" not in pagina.text
        r = consulta.post("/web/escaneo", data={"numero_oc": "OC-CONSULTA-1"})
        assert r.status_code == 403
        orden = consulta.get("/api/ordenes/numero/OC-CONSULTA-1").json()
        assert orden["estado_actual"] == "CREACION"

    def test_la_base_solo_acepta_roles_validos(self, client):
        db = database.SessionLocal()
        try:
            db.add(Usuario(username="rol-raro", nombre_completo="X", password_hash="x",
                           rol="superusuario"))
            with pytest.raises(IntegrityError):
                db.commit()
        finally:
            db.rollback()
            db.close()


class TestCorreccionesRestauradas:
    def test_duplicado_en_minusculas_devuelve_409(self, client):
        _crear_oc(client, "OC-CASE-001")
        r = client.post("/api/ordenes", json={"numero_oc": "oc-case-001", "tienda_id": 1,
                                              "proveedor_id": 1})
        assert r.status_code == 409

    def test_fila_fallida_del_excel_no_tumba_el_lote(self, client):
        r = client.post("/api/dashboard/carga-excel", files=_excel([
            ["numero_oc", "proveedor_codigo", "tienda_codigo"],
            ["OC-LOTE-1", "P001", "T001"],
            ["oc-lote-1", "P001", "T001"],  # duplicada con otras mayúsculas
            ["OC-LOTE-2", "P001", "T001"],
        ]))
        assert r.status_code == 200, r.text
        assert r.json()["creadas"] == 2
        assert len(r.json()["errores"]) == 1 and "Fila 3" in r.json()["errores"][0]

    def test_excel_sin_columna_proveedor_se_reporta_como_faltante(self, client):
        r = client.post("/api/dashboard/carga-excel",
                        files=_excel([["numero_oc", "tienda_codigo"], ["OC-SINPROV", "T001"]]))
        assert "obligatorios" in r.json()["errores"][0]

    def test_excel_xls_rechazado(self, client):
        r = client.post("/api/dashboard/carga-excel",
                        files={"archivo": ("viejo.xls", b"x", "application/vnd.ms-excel")})
        assert r.status_code == 400

    def test_autor_del_historial_es_el_usuario_de_la_sesion(self, client):
        orden = _crear_oc(client, "OC-AUDIT-1")
        r = client.patch(f"/api/ordenes/{orden['id']}/avanzar",
                         json={"observaciones": "x", "usuario": "gerente_general"})
        assert {h["usuario"] for h in r.json()["historial"]} == {settings.admin_username}

    def test_escaneo_registra_al_usuario_de_la_sesion(self, client):
        _crear_oc(client, "OC-AUDIT-2")
        client.post("/api/ordenes/escaneo", json={"numero_oc": "OC-AUDIT-2", "usuario": "otro"})
        orden = client.get("/api/ordenes/numero/OC-AUDIT-2").json()
        assert orden["historial"][-1]["usuario"] == settings.admin_username

    def test_tracking_publico_no_expone_usuarios_internos(self, client):
        _crear_oc(client, "OC-PRIV-1")
        client.post("/api/auth/logout")
        historial = client.get("/api/ordenes/numero/OC-PRIV-1/timeline").json()["historial"]
        assert all(h["usuario"] is None for h in historial)

    def test_tiempos_de_transito_en_orden_del_flujo(self, client):
        codigos = [c["estado_codigo"] for c in client.get("/api/catalogos/config-transito").json()]
        assert codigos[0] == "CREACION" and codigos[-1] == "TRANSPORTE_FINAL"

    def test_health_verifica_la_base(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200 and r.json()["database"] == "conectada"


class TestUrgenciaEnBackend:
    HOY = date(2026, 12, 1)

    @pytest.mark.parametrize("estado, dias, esperado", [
        ("TRANSPORTE_FINAL", -9, "entregada"),
        ("PROCESAMIENTO_CEDI", -1, "vencida"),
        ("CEDI_ORIGEN", 0, "urgente"),
        ("CEDI_ORIGEN", 2, "urgente"),
        ("CEDI_ORIGEN", 3, "proxima"),
        ("CEDI_ORIGEN", 5, "proxima"),
        ("CEDI_ORIGEN", 6, "calma"),
    ])
    def test_escala_de_urgencia(self, estado, dias, esperado):
        assert calcular_urgencia(estado, self.HOY + timedelta(days=dias), self.HOY) == esperado

    def test_sin_fecha_estimada_es_calma(self):
        assert calcular_urgencia("CREACION", None, self.HOY) == "calma"

    def test_porcentaje_de_avance(self):
        assert porcentaje_avance("CREACION") == 0
        assert porcentaje_avance("TRANSPORTE_INTERNACIONAL") == 40
        assert porcentaje_avance("TRANSPORTE_FINAL") == 100

    def test_la_api_entrega_urgencia_y_avance(self, client):
        _crear_oc(client, "OC-URG-1", fecha_creacion=str(hoy() - timedelta(days=40)))
        fila = client.get("/api/ordenes").json()[0]
        assert fila["urgencia"] == "vencida" and fila["dias_restantes"] < 0
        assert fila["progreso"] == 0
        detalle = client.get(f"/api/ordenes/{fila['id']}").json()
        assert detalle["urgencia"] == "vencida"
        timeline = client.get("/api/ordenes/numero/OC-URG-1/timeline").json()
        assert timeline["urgencia"] == "vencida"


class TestUltimoHito:
    def test_procesamiento_cuenta_como_en_transito(self, client):
        orden = _crear_oc(client, "OC-PROC-1")
        assert _avanzar(client, orden["id"], 4)["estado_actual"] == "PROCESAMIENTO_CEDI"
        assert client.get("/api/dashboard/resumen").json()["ordenes_en_transito"] == 1

    def test_ultimo_hito_cierra_la_oc(self, client):
        orden = _crear_oc(client, "OC-ENTREGA-1")
        data = _avanzar(client, orden["id"], 5)
        assert data["estado_actual"] == "TRANSPORTE_FINAL"
        assert data["urgencia"] == "entregada" and data["progreso"] == 100
        assert client.get("/api/dashboard/resumen").json()["ordenes_en_transito"] == 0
        hitos = client.get("/api/ordenes/numero/OC-ENTREGA-1/timeline").json()["hitos"]
        assert len(hitos) == 6
        assert {h["estado_visual"] for h in hitos} == {"completado"}


class TestDatosDemo:
    def test_carga_20_oc_con_todos_los_niveles_de_urgencia(self, client):
        db = database.SessionLocal()
        try:
            assert cargar_datos_demo(db) == len(ORDENES_DEMO) == 20
        finally:
            db.close()
        niveles = {o["urgencia"] for o in client.get("/api/ordenes").json()}
        assert niveles == {"entregada", "vencida", "urgente", "proxima", "calma"}

    def test_la_carga_es_idempotente(self, client):
        db = database.SessionLocal()
        try:
            cargar_datos_demo(db)
            assert cargar_datos_demo(db) == 0
            assert db.query(OrdenCompra).count() == 20
        finally:
            db.close()

    def test_el_historial_de_demo_es_coherente(self, client):
        db = database.SessionLocal()
        try:
            cargar_datos_demo(db)
        finally:
            db.close()
        orden = client.get("/api/ordenes/numero/4500091017").json()  # entregada
        assert [h["estado"] for h in orden["historial"]][-1] == "TRANSPORTE_FINAL"
        assert len(orden["historial"]) == 6
        fechas = [h["fecha_registro"] for h in orden["historial"]]
        assert fechas == sorted(fechas)


class TestCuentasDemo:
    def test_crea_las_cuentas_con_su_rol(self, client, monkeypatch):
        monkeypatch.setattr(settings, "coordinador_password", "Coordinador2026")
        monkeypatch.setattr(settings, "consulta_password", "Consulta2026")
        monkeypatch.setattr(settings, "gerencia_password", "Gerencia2026")
        db = database.SessionLocal()
        try:
            seed_cuentas_demo(db)
            roles = {u.username: u.rol for u in db.query(Usuario).all()}
        finally:
            db.close()
        assert roles["coordinador"] == ROL_ADMINISTRADOR
        assert roles["consulta"] == ROL_USUARIO
        assert roles["gerencia"] == ROL_USUARIO
        client.post("/api/auth/logout")
        r = client.post("/api/auth/login",
                        json={"username": "consulta", "password": "Consulta2026"})
        assert r.status_code == 200 and r.json()["rol"] == ROL_USUARIO

    def test_sin_contrasena_no_crea_la_cuenta(self, client, monkeypatch):
        for variable in ("coordinador_password", "consulta_password", "gerencia_password"):
            monkeypatch.setattr(settings, variable, None)
        db = database.SessionLocal()
        try:
            seed_cuentas_demo(db)
            assert db.query(Usuario).filter_by(username="consulta").first() is None
        finally:
            db.close()
