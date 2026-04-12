from sqlalchemy import Column, Integer, String, DateTime, Date, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class Paciente(Base):
    __tablename__ = "pacientes"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    cpf = Column(String(14), unique=True, index=True, nullable=False)
    telefone = Column(String(20))
    data_nascimento = Column(Date)
    alergias = Column(Text)
    data_cadastro = Column(DateTime, default=datetime.utcnow)

    historicos = relationship("HistoricoMedico", back_populates="paciente")
    anamneses = relationship("Anamnese", back_populates="paciente")

class HistoricoMedico(Base):
    __tablename__ = "historicos_medicos"
    id = Column(Integer, primary_key=True, index=True)
    data_registro = Column(DateTime, default=datetime.utcnow)
    descricao = Column(Text, nullable=False)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"))
    paciente = relationship("Paciente", back_populates="historicos")

class Anamnese(Base):
    __tablename__ = "anamneses"
    id = Column(Integer, primary_key=True, index=True)
    data_preenchimento = Column(DateTime, default=datetime.utcnow)
    pergunta_1 = Column(Text)
    pergunta_2 = Column(Text)
    observacoes_gerais = Column(Text)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"))
    paciente = relationship("Paciente", back_populates="anamneses")