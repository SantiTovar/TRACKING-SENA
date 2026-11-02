"""Esquemas del servicio web de registro e inicio de sesión."""

from pydantic import BaseModel, Field


class RegistroRequest(BaseModel):
    """Datos para crear una cuenta."""

    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(..., min_length=8, max_length=200)


class AccesoRequest(BaseModel):
    """Credenciales para iniciar sesión."""

    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=200)


class MensajeOut(BaseModel):
    """Respuesta simple con un mensaje de texto."""

    mensaje: str
