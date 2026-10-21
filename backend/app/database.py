"""Conexión y sesión SQLAlchemy."""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Base declarativa para modelos ORM."""


# PostgreSQL es el único motor soportado (docs/decisiones/ADR-001).
# pool_pre_ping descarta conexiones que el servidor cerró (p. ej. Neon al suspenderse).
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=settings.debug,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Dependencia FastAPI: entrega sesión y cierra al finalizar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
