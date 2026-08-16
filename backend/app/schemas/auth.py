"""Esquemas de autenticación."""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=200)


class UsuarioOut(BaseModel):
    id: int
    username: str
    nombre_completo: str

    model_config = {"from_attributes": True}


class CambiarPasswordRequest(BaseModel):
    password_actual: str = Field(..., min_length=1, max_length=200)
    password_nueva: str = Field(..., min_length=8, max_length=200)
