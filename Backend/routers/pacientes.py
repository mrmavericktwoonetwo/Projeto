"""Endpoints de pacientes (REQ03, REQ04), histórico e anexos."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import crud
import schemas
from database import get_db

router = APIRouter(prefix="/pacientes", tags=["Pacientes"])


@router.get("/", response_model=list[schemas.PacienteOut])
def listar(busca: str | None = None, db: Session = Depends(get_db)):
    return crud.listar_pacientes(db, busca)


@router.get("/{paciente_id}", response_model=schemas.PacienteOut)
def detalhar(paciente_id: int, db: Session = Depends(get_db)):
    pac = crud.obter_paciente(db, paciente_id)
    if not pac:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")
    return pac


@router.post("/", response_model=schemas.PacienteOut, status_code=201)
def cadastrar(dados: schemas.PacienteCriar, db: Session = Depends(get_db)):
    # REQ03: CPF com 11 dígitos (validado no schema) e sem duplicidade.
    if not dados.cpf.isdigit():
        raise HTTPException(status_code=422, detail="CPF deve conter apenas números.")
    if crud.cpf_existe(db, dados.cpf):
        raise HTTPException(status_code=409, detail="Já existe paciente com este CPF.")
    return crud.criar_paciente(db, dados)


@router.put("/{paciente_id}", response_model=schemas.PacienteOut)
def editar(paciente_id: int, dados: schemas.PacienteEditar, db: Session = Depends(get_db)):
    pac = crud.editar_paciente(db, paciente_id, dados)
    if not pac:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")
    return pac


@router.get("/{paciente_id}/historico", response_model=list[schemas.HistoricoOut])
def historico(paciente_id: int, db: Session = Depends(get_db)):
    return crud.historico_paciente(db, paciente_id)


@router.get("/{paciente_id}/anexos", response_model=list[schemas.AnexoOut])
def anexos(paciente_id: int, db: Session = Depends(get_db)):
    return crud.anexos_paciente(db, paciente_id)


@router.post("/{paciente_id}/anexos", response_model=schemas.AnexoOut, status_code=201)
def add_anexo(paciente_id: int, dados: schemas.AnexoCriar, db: Session = Depends(get_db)):
    if not crud.obter_paciente(db, paciente_id):
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")
    return crud.adicionar_anexo(db, paciente_id, dados)
