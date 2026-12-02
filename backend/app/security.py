"""Hashing de contraseñas, emisión/verificación de JWT y guardia de rutas."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.usuario import ROL_ADMINISTRADOR, Usuario

COOKIE_NAME = "access_token"
JWT_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Genera el hash bcrypt de una contraseña en texto plano."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Compara una contraseña en texto plano contra su hash bcrypt."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(username: str) -> str:
    """Emite un JWT firmado con el usuario como 'sub' y fecha de expiración."""
    expira = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {"sub": username, "exp": expira}
    return jwt.encode(payload, settings.secret_key, algorithm=JWT_ALGORITHM)


def _decode_token(token: str) -> str | None:
    """Decodifica el JWT y devuelve el usuario, o None si es inválido o expiró."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None
    return payload.get("sub")


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Usuario:
    """Dependencia FastAPI: exige una cookie de sesión válida y un usuario activo."""
    token = request.cookies.get(COOKIE_NAME)
    username = _decode_token(token) if token else None
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado. Inicia sesión para continuar.",
        )

    usuario = db.query(Usuario).filter_by(username=username, activo=True).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión inválida. Inicia sesión de nuevo.",
        )
    return usuario


def require_admin(usuario: Usuario = Depends(get_current_user)) -> Usuario:
    """Dependencia FastAPI: exige sesión y rol administrador.

    Se usa en toda ruta que crea, modifica o elimina datos. Un usuario con rol
    "usuario" puede consultar, pero aquí recibe 403 (prohibido): está
    autenticado, solo que su rol no le permite la acción.
    """
    if usuario.rol != ROL_ADMINISTRADOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu rol solo permite consultar. Pide a un administrador que haga este cambio.",
        )
    return usuario

