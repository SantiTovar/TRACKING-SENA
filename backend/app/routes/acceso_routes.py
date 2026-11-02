"""Servicio web de registro e inicio de sesión (evidencia AA5-EV01).

Recibe un usuario y una contraseña:

* ``POST /api/acceso/registro`` crea la cuenta.
* ``POST /api/acceso/login`` valida las credenciales y responde
  "Autenticación satisfactoria" o, si fallan, "Error en la autenticación".
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.cuenta_servicio import CuentaServicio
from app.rate_limit import (
    excede_limite,
    limpiar_intentos,
    registrar_intento_fallido,
)
from app.schemas.acceso import AccesoRequest, MensajeOut, RegistroRequest
from app.security import hash_password, verify_password

router = APIRouter(prefix="/api/acceso", tags=["Registro e inicio de sesión"])

MENSAJE_OK = "Autenticación satisfactoria"
MENSAJE_ERROR = "Error en la autenticación"


@router.post("/registro", response_model=MensajeOut, status_code=status.HTTP_201_CREATED)
def registrar(datos: RegistroRequest, db: Session = Depends(get_db)):
    """Registra un usuario nuevo. La contraseña se guarda cifrada con bcrypt."""
    username = datos.username.strip().lower()
    if db.query(CuentaServicio).filter_by(username=username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El usuario ya está registrado",
        )
    db.add(CuentaServicio(username=username, password_hash=hash_password(datos.password)))
    db.commit()
    return MensajeOut(mensaje="Usuario registrado correctamente")


@router.post("/login", response_model=MensajeOut)
def iniciar_sesion(datos: AccesoRequest, request: Request, db: Session = Depends(get_db)):
    """Valida usuario y contraseña. Devuelve 200 si son correctos y 401 si no."""
    ip = request.client.host if request.client else "desconocido"
    username = datos.username.strip().lower()
    clave_limite = f"acceso:{ip}:{username}"

    if excede_limite(clave_limite):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos fallidos. Espera unos minutos.",
        )

    cuenta = db.query(CuentaServicio).filter_by(username=username).first()
    if not cuenta or not verify_password(datos.password, cuenta.password_hash):
        registrar_intento_fallido(clave_limite)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=MENSAJE_ERROR
        )

    limpiar_intentos(clave_limite)
    return MensajeOut(mensaje=MENSAJE_OK)
