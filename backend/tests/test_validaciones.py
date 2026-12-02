"""Pruebas de validación del módulo de Órdenes de Compra (evidencia AA3-EV02).

Cada caso envía un dato inválido (o un valor límite válido) y comprueba el
código HTTP y el mensaje en español que recibe el usuario. Cubre fechas,
números, textos, caracteres especiales y longitudes.
"""

from datetime import timedelta

import pytest

from app.config import hoy

HOY = hoy()


def _payload(**cambios) -> dict:
    """OC válida de base; cada prueba cambia solo el campo que valida."""
    datos = {
        "numero_oc": "OC-VAL-001",
        "fecha_creacion": str(HOY),
        "tienda_id": 1,
        "proveedor_id": 1,
        "unidades": 10,
        "valor_declarado": 1500000,
        "tipo_mercancia": "Calzado",
        "observaciones": "Prueba de validación",
    }
    datos.update(cambios)
    return datos


def _mensajes(response) -> str:
    """Une los mensajes de error de la respuesta para buscar texto en ellos."""
    detalle = response.json()["detail"]
    if isinstance(detalle, list):
        return " | ".join(e["msg"] for e in detalle)
    return detalle


# (id del caso, campos que cambian, mensaje esperado)
CASOS_INVALIDOS = [
    # --- Textos y longitudes ---
    ("V01-oc-vacio", {"numero_oc": ""}, "al menos 3 caracteres"),
    ("V02-oc-corto", {"numero_oc": "OC"}, "al menos 3 caracteres"),
    ("V03-oc-largo", {"numero_oc": "OC-" + "1" * 28}, "máximo 30 caracteres"),
    ("V04-tipo-largo", {"tipo_mercancia": "A" * 151}, "máximo 150 caracteres"),
    ("V05-obs-larga", {"observaciones": "x" * 501}, "máximo 500 caracteres"),
    # --- Caracteres especiales ---
    ("V06-oc-script", {"numero_oc": "<script>"}, "caracteres especiales"),
    ("V07-oc-sql", {"numero_oc": "OC-1';DROP"}, "caracteres especiales"),
    ("V08-oc-espacios", {"numero_oc": "OC 2026 01"}, "caracteres especiales"),
    ("V09-oc-simbolos", {"numero_oc": "OC#2026@01"}, "caracteres especiales"),
    ("V10-oc-guion-final", {"numero_oc": "OC-2026-"}, "caracteres especiales"),
    # --- Fechas ---
    ("V11-fecha-futura", {"fecha_creacion": str(HOY + timedelta(days=1))}, "posterior a hoy"),
    ("V12-fecha-inexistente", {"fecha_creacion": "2026-02-30"}, "fecha válida"),
    ("V13-fecha-formato", {"fecha_creacion": "28/10/2026"}, "fecha válida"),
    # --- Números ---
    ("V14-unidades-negativas", {"unidades": -5}, "mayor o igual a 0"),
    ("V15-unidades-texto", {"unidades": "diez"}, "número entero"),
    ("V16-unidades-decimal", {"unidades": 2.5}, "número entero"),
    ("V17-unidades-exceso", {"unidades": 1_000_001}, "menor o igual a 1000000"),
    ("V18-valor-negativo", {"valor_declarado": -1}, "mayor o igual a 0"),
    ("V19-valor-texto", {"valor_declarado": "mil"}, "debe ser un número"),
    ("V20-tienda-cero", {"tienda_id": 0}, "mayor que 0"),
    # --- Obligatorios ---
    ("V21-sin-proveedor", {"proveedor_id": None}, "Proveedor: es obligatorio"),
]


@pytest.mark.parametrize(
    "cambios, esperado",
    [(c, e) for _, c, e in CASOS_INVALIDOS],
    ids=[i for i, _, _ in CASOS_INVALIDOS],
)
def test_crear_oc_rechaza_datos_invalidos(client, cambios, esperado):
    response = client.post("/api/ordenes", json=_payload(**cambios))
    assert response.status_code == 422
    assert esperado in _mensajes(response)


def test_v22_campo_obligatorio_ausente(client):
    datos = _payload()
    del datos["numero_oc"]
    response = client.post("/api/ordenes", json=datos)
    assert response.status_code == 422
    assert "Número OC: es obligatorio" in _mensajes(response)


# (id, campos, descripción) — valores límite que SÍ deben aceptarse
CASOS_VALIDOS_LIMITE = [
    ("L01-oc-3-caracteres", {"numero_oc": "OC1"}),
    ("L02-oc-30-caracteres", {"numero_oc": "OC-" + "9" * 27}),
    ("L03-oc-minusculas", {"numero_oc": "oc-min-01"}),
    ("L04-fecha-hoy", {"fecha_creacion": str(HOY)}),
    ("L05-unidades-cero", {"unidades": 0}),
    ("L06-unidades-maximo", {"unidades": 1_000_000}),
    ("L07-sin-fecha", {"fecha_creacion": None}),
    ("L08-tildes-en-texto", {"tipo_mercancia": "Calzado y artículos deportivos ñ"}),
]


@pytest.mark.parametrize(
    "cambios",
    [c for _, c in CASOS_VALIDOS_LIMITE],
    ids=[i for i, _ in CASOS_VALIDOS_LIMITE],
)
def test_crear_oc_acepta_valores_limite(client, cambios):
    response = client.post("/api/ordenes", json=_payload(**cambios))
    assert response.status_code == 201, response.text


def test_v23_tienda_inexistente(client):
    response = client.post("/api/ordenes", json=_payload(tienda_id=999))
    assert response.status_code == 404
    assert _mensajes(response) == "Tienda no encontrada"


def test_v24_oc_duplicada(client):
    client.post("/api/ordenes", json=_payload())
    response = client.post("/api/ordenes", json=_payload(numero_oc="oc-val-001"))
    assert response.status_code == 409
    assert "Ya existe una OC" in _mensajes(response)


def test_v25_escaneo_caracteres_especiales(client):
    response = client.post("/api/ordenes/escaneo", json={"numero_oc": "OC<1>"})
    assert response.status_code == 422
    assert "caracteres especiales" in _mensajes(response)


def test_v26_escaneo_oc_inexistente(client):
    response = client.post("/api/ordenes/escaneo", json={"numero_oc": "OC-NO-EXISTE"})
    assert response.status_code == 404
    assert "No se encontró la OC" in _mensajes(response)


def test_v27_escaneo_oc_finalizada(client):
    client.post("/api/ordenes", json=_payload(numero_oc="OC-FIN-001"))
    for _ in range(5):  # CREACION -> ... -> TRANSPORTE_FINAL
        client.post("/api/ordenes/escaneo", json={"numero_oc": "OC-FIN-001"})
    response = client.post("/api/ordenes/escaneo", json={"numero_oc": "OC-FIN-001"})
    assert response.status_code == 400
    assert "completó todos los hitos" in _mensajes(response)


def test_v28_tracking_oc_inexistente(client):
    response = client.get("/api/ordenes/numero/OC-NO-EXISTE/timeline")
    assert response.status_code == 404


def test_v29_sin_sesion_no_crea_oc(client):
    client.post("/api/auth/logout")
    client.cookies.clear()
    response = client.post("/api/ordenes", json=_payload(numero_oc="OC-SIN-SESION"))
    assert response.status_code == 401
