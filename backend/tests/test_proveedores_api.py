"""Pruebas de la API de proveedores: consulta, actualización y eliminación (AA5-EV03)."""

import pytest


@pytest.fixture()
def cliente(cliente_app):
    """Cliente con sesión de administrador sobre la base de pruebas."""
    with cliente_app(iniciar_sesion=True, catalogo_de_prueba=False) as c:
        yield c


def _crear(cliente, codigo="PX01"):
    r = cliente.post(
        "/api/catalogos/proveedores",
        json={"codigo": codigo, "nombre": "Proveedor X", "pais": "Chile"},
    )
    assert r.status_code == 201
    return r.json()


def test_consultar_proveedor_por_id(cliente):
    p = _crear(cliente)
    r = cliente.get(f"/api/catalogos/proveedores/{p['id']}")
    assert r.status_code == 200 and r.json()["codigo"] == "PX01"


def test_consultar_proveedor_inexistente_devuelve_404(cliente):
    assert cliente.get("/api/catalogos/proveedores/99999").status_code == 404


def test_actualizar_solo_los_campos_enviados(cliente):
    p = _crear(cliente)
    r = cliente.put(f"/api/catalogos/proveedores/{p['id']}", json={"pais": "Perú"})
    assert r.status_code == 200
    assert r.json()["pais"] == "Perú" and r.json()["nombre"] == "Proveedor X"


def test_actualizar_con_nombre_demasiado_corto_devuelve_422(cliente):
    p = _crear(cliente)
    r = cliente.put(f"/api/catalogos/proveedores/{p['id']}", json={"nombre": "A"})
    assert r.status_code == 422


def test_eliminar_es_logico_y_desaparece_del_listado(cliente):
    p = _crear(cliente)
    assert cliente.delete(f"/api/catalogos/proveedores/{p['id']}").status_code == 204
    codigos = [x["codigo"] for x in cliente.get("/api/catalogos/proveedores").json()]
    assert "PX01" not in codigos
    assert cliente.get(f"/api/catalogos/proveedores/{p['id']}").status_code == 404


def test_rutas_exigen_sesion(cliente):
    cliente.post("/api/auth/logout")
    assert cliente.get("/api/catalogos/proveedores/1").status_code == 401
