"""Conexión y sesión SQLAlchemy."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Base declarativa para modelos ORM."""


_connect_args = {}
if settings.database_url.startswith("sqlite"):
    _connect_args["check_same_thread"] = False

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=settings.debug,
    connect_args=_connect_args,
)

if settings.database_url.startswith("sqlite"):
    # SQLite ignora las FOREIGN KEY salvo que se activen por conexión;
    # sin esto, las FK declaradas en los modelos no se validarían en dev/tests.
    @event.listens_for(engine, "connect")
    def _habilitar_fk_sqlite(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Dependencia FastAPI: entrega sesión y cierra al finalizar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
