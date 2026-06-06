"""Endpoints de consultas/agenda (REQ05, REQ06) e dados analíticos (item 8.3)."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import crud
import schemas
from database import get_db

router = APIRouter(prefix="/consultas", tags=["Consultas"])


@router.get("/", response_model=list[schemas.ConsultaOut])
def listar(
    inicio: datetime | None = None,
    fim: datetime | None = None,
    db: Session = Depends(get_db),
):
    return crud.listar_consultas(db, inicio, fim)


@router.post("/", response_model=schemas.ConsultaOut, status_code=201)
def agendar(dados: schemas.ConsultaCriar, db: Session = Depends(get_db)):
    # REQ05: impede dois pacientes no mesmo horário para o mesmo dentista.
    if crud.horario_ocupado(db, dados.func_id, dados.data_hora):
        raise HTTPException(
            status_code=409,
            detail="Já existe consulta neste horário para este dentista.",
        )
    return crud.criar_consulta(db, dados)


@router.patch("/{consulta_id}", response_model=schemas.ConsultaOut)
def atualizar(
    consulta_id: int, dados: schemas.ConsultaPatch, db: Session = Depends(get_db)
):
    # REQ06: finalizar ou cancelar. Cancelar libera o horário automaticamente,
    # pois deixa de contar como "ocupado" na verificação de conflito.
    c = crud.atualizar_status_consulta(db, consulta_id, dados.status)
    if not c:
        raise HTTPException(status_code=404, detail="Consulta não encontrada.")
    return c


@router.get("/analise/faturamento-por-dentista")
def faturamento_por_dentista(db: Session = Depends(get_db)):
    linhas = crud.faturamento_por_dentista(db)
    return [
        {"dentista": l.dentista, "total_consultas": l.total_consultas,
         "faturamento": float(l.faturamento)}
        for l in linhas
    ]
