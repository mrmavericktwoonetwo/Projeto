"""Endpoints de autenticação (REQ02)."""
import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import crud
import schemas
from database import get_db

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/login", response_model=schemas.LoginResposta)
def login(dados: schemas.LoginEntrada, db: Session = Depends(get_db)):
    f = crud.autenticar(db, dados.email, dados.senha)
    if not f:
        # REQ02: mensagem de erro clara para credenciais inválidas.
        raise HTTPException(status_code=401, detail="E-mail ou senha inválidos.")
    return schemas.LoginResposta(
        token=secrets.token_hex(16), func_id=f.func_id, nome=f.nome, papel=f.papel
    )


@router.get("/funcionarios", response_model=list[schemas.FuncionarioOut])
def funcionarios(db: Session = Depends(get_db)):
    return crud.listar_funcionarios(db)
