from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import urllib

# Montando a conexão para o seu servidor LUCCA
params = urllib.parse.quote_plus(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=LUCCA;"
    "DATABASE=clinica_odonto;"
    "Trusted_Connection=yes;"
)

# mssql+pyodbc indica ao SQLAlchemy que usaremos SQL Server via driver ODBC
SQLALCHEMY_DATABASE_URL = f"mssql+pyodbc:///?odbc_connect={params}"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()