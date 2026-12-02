"""Pruebas del servicio web de registro e inicio de sesión (AA5-EV01)."""

import pytest


@pytest.fixture()
def cliente(cliente_app):
    """Cliente sin sesión sobre la base de pruebas (el servicio de acceso es público)."""
    with cliente_app(iniciar_sesion=False, catalogo_de_prueba=False) as c:
        yield c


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
