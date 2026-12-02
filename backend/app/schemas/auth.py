"""Esquemas de autenticación."""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Datos de entrada para iniciar sesión."""

    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=200)


class UsuarioOut(BaseModel):
    """Datos públicos del usuario (sin contraseña)."""

    id: int
    username: str
    nombre_completo: str
    rol: str

    model_config = {"from_attributes": True}


class CambiarPasswordRequest(BaseModel):
    """Datos para cambiar la contraseña; la nueva exige mínimo 8 caracteres."""

    password_actual: str = Field(..., min_length=1, max_length=200)
    password_nueva: str = Field(..., min_length=8, max_length=200)
