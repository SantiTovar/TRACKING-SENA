"""Traducción a español de los mensajes de error de validación."""

# Nombres legibles de los campos que aparecen en los formularios.
NOMBRES_CAMPO = {
    "numero_oc": "Número OC",
    "fecha_creacion": "Fecha",
    "tienda_id": "Tienda destino",
    "proveedor_id": "Proveedor",
    "agrupacion_id": "Agrupación",
    "unidades": "Unidades",
    "tipo_mercancia": "Tipo de mercancía",
    "valor_declarado": "Valor declarado",
    "observaciones": "Observaciones",
    "punto_escaneo": "Punto de escaneo",
    "usuario": "Usuario",
    "username": "Usuario",
    "password": "Contraseña",
}


def _numero(valor) -> str:
    """Muestra 0.0 como 0 y 1000000.0 como 1000000 en los mensajes."""
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor)


def _texto_error(error: dict) -> str:
    """Devuelve el mensaje en español para un error de Pydantic."""
    tipo = error.get("type", "")
    ctx = error.get("ctx") or {}

    # Campo ausente, o enviado vacío (null) cuando se esperaba un valor.
    if tipo == "missing" or ("input" in error and error["input"] is None):
        return "es obligatorio"
    if tipo == "string_too_short":
        return f"debe tener al menos {ctx.get('min_length')} caracteres"
    if tipo == "string_too_long":
        return f"debe tener máximo {ctx.get('max_length')} caracteres"
    if tipo in ("int_parsing", "int_type", "int_from_float"):
        return "debe ser un número entero"
    if tipo in ("float_parsing", "float_type"):
        return "debe ser un número"
    if tipo in ("date_parsing", "date_from_datetime_parsing", "date_type"):
        return "debe ser una fecha válida con formato AAAA-MM-DD"
    if tipo == "greater_than":
        return f"debe ser mayor que {_numero(ctx.get('gt'))}"
    if tipo == "greater_than_equal":
        return f"debe ser mayor o igual a {_numero(ctx.get('ge'))}"
    if tipo == "less_than_equal":
        return f"debe ser menor o igual a {_numero(ctx.get('le'))}"
    if tipo in ("string_type",):
        return "debe ser texto"
    if tipo == "value_error":
        # Errores propios (validadores del esquema): quitar el prefijo de Pydantic.
        return str(error.get("msg", "")).removeprefix("Value error, ")
    return str(error.get("msg", "valor no válido"))


def traducir_errores(errores: list[dict]) -> list[dict]:
    """Convierte la lista de errores de FastAPI a mensajes en español.

    Mantiene la estructura estándar (``loc``, ``msg``, ``type``) para no
    romper a los clientes de la API; solo cambia el texto de ``msg``.
    """
    traducidos = []
    for error in errores:
        loc = error.get("loc", ())
        campo = loc[-1] if loc else ""
        nombre = NOMBRES_CAMPO.get(str(campo), str(campo))
        mensaje = _texto_error(error)
        traducidos.append(
            {
                "loc": list(loc),
                "msg": f"{nombre}: {mensaje}" if nombre else mensaje,
                "type": error.get("type"),
            }
        )
    return traducidos
