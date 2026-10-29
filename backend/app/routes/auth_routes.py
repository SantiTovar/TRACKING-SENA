"""Rutas de autenticación: login, logout, usuario actual y cambio de contraseña."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.usuario import Usuario
from app.rate_limit import excede_limite, limpiar_intentos, registrar_intento_fallido
from app.schemas.auth import CambiarPasswordRequest, LoginRequest, UsuarioOut
from app.security import (
    COOKIE_NAME,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


@router.post("/login", response_model=UsuarioOut)
def login(
    datos: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Valida credenciales, aplica límite de intentos y entrega la cookie de sesión JWT."""
    ip = request.client.host if request.client else "desconocido"
    clave_limite = f"{ip}:{datos.username.strip().lower()}"

    if excede_limite(clave_limite):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos fallidos. Espera unos minutos antes de volver a intentar.",
        )

    usuario = (
        db.query(Usuario).filter_by(username=datos.username.strip(), activo=True).first()
    )
    if not usuario or not verify_password(datos.password, usuario.password_hash):
        registrar_intento_fallido(clave_limite)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos.",
        )
    limpiar_intentos(clave_limite)

    token = create_access_token(usuario.username)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    return usuario


@router.post("/logout")
def logout(response: Response):
    """Cierra la sesión eliminando la cookie del token."""
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"mensaje": "Sesión cerrada."}


@router.get("/me", response_model=UsuarioOut)
def me(usuario: Usuario = Depends(get_current_user)):
    """Devuelve los datos del usuario autenticado."""
    return usuario


@router.post("/cambiar-password")
def cambiar_password(
    datos: CambiarPasswordRequest,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cambia la contraseña del usuario tras verificar la contraseña actual."""
    if not verify_password(datos.password_actual, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La contraseña actual no es correcta.",
        )
    usuario.password_hash = hash_password(datos.password_nueva)
    db.commit()
    return {"mensaje": "Contraseña actualizada correctamente."}
