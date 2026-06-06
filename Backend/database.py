"""Conexão com o banco PostgreSQL (engine + sessão SQLAlchemy)."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# A URL vem das variáveis de ambiente (.env). Fallback para rodar local sem Docker.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://clinica:clinica123@localhost:5432/clinica_db",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependência do FastAPI: abre uma sessão por requisição e fecha no fim."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
