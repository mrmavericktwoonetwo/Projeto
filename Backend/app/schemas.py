from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, List

# Esquema para o Histórico Médico
class HistoricoBase(BaseModel):
    descricao: str

class HistoricoCreate(HistoricoBase):
    pass

class Historico(HistoricoBase):
    id: int
    data_registro: datetime
    paciente_id: int

    class Config:
        from_attributes = True

# Esquema para o Paciente
class PacienteBase(BaseModel):
    nome: str
    cpf: str
    telefone: Optional[str] = None
    data_nascimento: Optional[date] = None
    alergias: Optional[str] = None

class PacienteCreate(PacienteBase):
    pass

class Paciente(PacienteBase):
    id: int
    data_cadastro: datetime

    class Config:
        from_attributes = True