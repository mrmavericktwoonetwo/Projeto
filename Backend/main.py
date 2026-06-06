"""Ponto de entrada do backend FastAPI.

Sobe a aplicação, registra os routers (auth, pacientes, consultas) e cria as
tabelas no PostgreSQL caso ainda não existam. A documentação automática fica
disponível em /docs (Swagger UI) — usada pelo frontend para conhecer o contrato.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import models
from database import Base, engine
from routers import auth, consultas, pacientes

# Cria as tabelas a partir dos modelos (idempotente).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="API - Clínica Odontológica (Nobuyuki)",
    description="Backend do sistema de gestão. Grupo 4 - PRO3151.",
    version="2.0.0",
)

# Permite que o frontend (Streamlit) consuma a API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(pacientes.router)
app.include_router(consultas.router)


@app.get("/", tags=["Saúde"])
def raiz():
    return {"status": "ok", "servico": "backend clinica-odonto", "docs": "/docs"}
