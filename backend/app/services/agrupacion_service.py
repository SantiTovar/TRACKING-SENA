"""Servicio de agrupaciones."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.agrupacion import Agrupacion
from app.schemas.dashboard import AgrupacionCreate, AgrupacionOut


class AgrupacionService:
    """Reglas de negocio para agrupaciones (lotes/embarques) de OC."""

    def __init__(self, db: Session):
        """Recibe la sesión de base de datos de la petición."""
        self.db = db

    def listar(self) -> list[AgrupacionOut]:
        """Lista las agrupaciones de la más reciente a la más antigua."""
        items = self.db.query(Agrupacion).order_by(Agrupacion.created_at.desc()).all()
        return [AgrupacionOut.model_validate(a) for a in items]

    def crear(self, datos: AgrupacionCreate) -> AgrupacionOut:
        """Crea una agrupación validando que el código no esté repetido."""
        codigo = datos.codigo.upper().strip()
        if self.db.query(Agrupacion).filter_by(codigo=codigo).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Agrupación {codigo} ya existe",
            )
        agrupacion = Agrupacion(
            codigo=codigo,
            nombre=datos.nombre.strip(),
            descripcion=datos.descripcion,
        )
        self.db.add(agrupacion)
        self.db.commit()
        self.db.refresh(agrupacion)
        return AgrupacionOut.model_validate(agrupacion)

    def obtener_o_crear_por_codigo(self, codigo: str, nombre: str | None = None) -> Agrupacion:
        """Busca una agrupación por código y la crea si no existe (carga masiva)."""
        codigo = codigo.upper().strip()
        agrupacion = self.db.query(Agrupacion).filter_by(codigo=codigo).first()
        if agrupacion:
            return agrupacion
        agrupacion = Agrupacion(
            codigo=codigo,
            nombre=nombre or f"Agrupación {codigo}",
        )
        self.db.add(agrupacion)
        self.db.flush()
        return agrupacion
