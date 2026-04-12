from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import SessionLocal
from app.models import Paciente as PacienteModel
from app.schemas import Paciente, PacienteCreate
from fastapi import Response, status

app = FastAPI()

# Função para gerenciar a conexão com o banco
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def home():
    return {"mensagem": "API da Clínica Odontológica Online!"}

# ROTA PARA LISTAR (GET)
@app.get("/pacientes", response_model=List[Paciente])
def listar_pacientes(db: Session = Depends(get_db)):
    return db.query(PacienteModel).all()

# ROTA PARA CADASTRAR (POST)
@app.post("/pacientes", response_model=Paciente)
def cadastrar_paciente(paciente: PacienteCreate, db: Session = Depends(get_db)):
    # 1. Verifica se o CPF já existe para evitar duplicidade (Gestão de Integridade)
    db_paciente = db.query(PacienteModel).filter(PacienteModel.cpf == paciente.cpf).first()
    if db_paciente:
        raise HTTPException(status_code=400, detail="Este CPF já está cadastrado.")

# ROTA PARA EDITAR (PUT)
@app.put("/pacientes/{paciente_id}", response_model=Paciente)
def editar_paciente(paciente_id: int, dados_atualizados: PacienteCreate, db: Session = Depends(get_db)):
    # 1. Busca o paciente original
    db_paciente = db.query(PacienteModel).filter(PacienteModel.id == paciente_id).first()
    
    if not db_paciente:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")

    # 2. Transforma os dados novos em um dicionário
    update_data = dados_atualizados.model_dump()

    try:
        # 3. Atualiza campo por campo
        for campo, valor in update_data.items():
            setattr(db_paciente, campo, valor)

        db.commit()
        db.refresh(db_paciente)
        return db_paciente
        
    except Exception as e:
        db.rollback()
        # Isso vai nos mostrar no Swagger o erro real em vez de apenas "Erro 500"
        raise HTTPException(status_code=400, detail=f"Erro ao atualizar: {str(e)}")

# ROTA PARA EXCLUIR (DELETE)
@app.delete("/pacientes/{paciente_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_paciente(paciente_id: int, db: Session = Depends(get_db)):
    # 1. Busca o paciente no banco
    db_paciente = db.query(PacienteModel).filter(PacienteModel.id == paciente_id).first()
    
    # 2. Se não existir, erro 404
    if not db_paciente:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")

    # 3. Remove do banco de dados
    db.delete(db_paciente)
    db.commit()
    
    # Retornamos apenas uma resposta vazia de sucesso
    return Response(status_code=status.HTTP_204_NO_CONTENT)

    # 3. Atualiza os campos com os novos dados
    for campo, valor in dados_atualizados.model_dump().items():
        setattr(db_paciente, campo, valor)

    # 4. Salva as alterações no SQL Server
    db.commit()
    db.refresh(db_paciente)
    return db_paciente

    # 2. Converte o esquema do FastAPI para o Modelo do Banco de Dados
    novo_paciente = PacienteModel(**paciente.model_dump())
    
    # 3. Salva no SQL Server
    db.add(novo_paciente)
    db.commit()
    db.refresh(novo_paciente)
    return novo_paciente
