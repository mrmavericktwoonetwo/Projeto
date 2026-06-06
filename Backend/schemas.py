"""Schemas Pydantic — definem o formato do JSON de entrada e saída da API.

São eles que alimentam a documentação automática em /docs.
"""
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


# ---------- Autenticação ----------
class LoginEntrada(BaseModel):
    email: str
    senha: str


class LoginResposta(BaseModel):
    token: str
    func_id: int
    nome: str
    papel: str


# ---------- Funcionário ----------
class FuncionarioOut(BaseModel):
    func_id: int
    nome: str
    email: str
    papel: str

    class Config:
        from_attributes = True


# ---------- Histórico e anexos ----------
class HistoricoOut(BaseModel):
    data: str
    servico: str
    dentista: str
    valor: float

    class Config:
        from_attributes = True


class AnexoOut(BaseModel):
    categoria: str
    nome: str
    kb: float

    class Config:
        from_attributes = True


class AnexoCriar(BaseModel):
    categoria: Literal["raio_x", "documentos", "contratuais"]
    nome: str
    kb: float = 0


# ---------- Paciente ----------
class PacienteCriar(BaseModel):
    nome: str = Field(..., min_length=1)
    cpf: str = Field(..., min_length=11, max_length=11)
    telefone: Optional[str] = None
    anamnese: str = Field(..., min_length=1)
    ultima_consulta: Optional[str] = None
    procedimento: Optional[str] = None
    dentista: Optional[str] = None
    primeiro_atendimento: Optional[str] = None
    alerta_retorno: Optional[str] = None
    saldo_devedor: float = Field(default=0, ge=0)
    total_faturado: float = Field(default=0, ge=0)
    num_atendimentos: int = Field(default=0, ge=0)


class PacienteEditar(BaseModel):
    nome: Optional[str] = None
    cpf: Optional[str] = None
    telefone: Optional[str] = None
    anamnese: Optional[str] = None
    ultima_consulta: Optional[str] = None
    procedimento: Optional[str] = None
    dentista: Optional[str] = None
    primeiro_atendimento: Optional[str] = None
    alerta_retorno: Optional[str] = None
    saldo_devedor: Optional[float] = Field(default=None, ge=0)
    total_faturado: Optional[float] = Field(default=None, ge=0)
    num_atendimentos: Optional[int] = Field(default=None, ge=0)


class PacienteOut(BaseModel):
    paciente_id: int
    nome: str
    cpf: str
    telefone: Optional[str] = None
    anamnese: str
    ultima_consulta: Optional[str] = None
    procedimento: Optional[str] = None
    dentista: Optional[str] = None
    primeiro_atendimento: Optional[str] = None
    alerta_retorno: Optional[str] = None
    saldo_devedor: float
    total_faturado: float
    num_atendimentos: int

    class Config:
        from_attributes = True


# ---------- Consulta ----------
class ConsultaCriar(BaseModel):
    paciente_id: int
    func_id: int
    data_hora: datetime
    procedimento: str
    dentista: str
    valor: float = Field(..., gt=0)


class ConsultaPatch(BaseModel):
    status: Literal["finalizada", "cancelada"]


class ConsultaOut(BaseModel):
    consulta_id: int
    paciente_id: int
    func_id: int
    data_hora: datetime
    procedimento: str
    dentista: str
    valor: float
    status: str

    class Config:
        from_attributes = True
