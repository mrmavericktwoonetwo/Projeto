"""Modelos ORM (SQLAlchemy) — espelham as tabelas do PostgreSQL.

Tabelas: funcionarios, pacientes, consultas, historico_procedimentos, anexos.
As mesmas constraints estão no init.sql para reforçar a integridade no banco.
"""
from datetime import datetime

from sqlalchemy import (
    CheckConstraint, Column, DateTime, ForeignKey, Integer, Numeric, String, Text,
)
from sqlalchemy.orm import relationship

from database import Base


class Funcionario(Base):
    __tablename__ = "funcionarios"

    func_id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    senha_hash = Column(String(255), nullable=False)
    papel = Column(String(20), nullable=False)

    __table_args__ = (
        CheckConstraint("papel IN ('dentista','secretaria')", name="ck_papel"),
    )

    consultas = relationship("Consulta", back_populates="funcionario")


class Paciente(Base):
    __tablename__ = "pacientes"

    paciente_id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    cpf = Column(String(11), unique=True, nullable=False, index=True)
    telefone = Column(String(20))
    anamnese = Column(Text, nullable=False)
    ultima_consulta = Column(String(10))            # dd/mm/aaaa (texto, como no protótipo)
    procedimento = Column(String(50))
    dentista = Column(String(100))
    primeiro_atendimento = Column(String(10))
    alerta_retorno = Column(Text)
    saldo_devedor = Column(Numeric(10, 2), nullable=False, default=0)
    total_faturado = Column(Numeric(10, 2), nullable=False, default=0)
    num_atendimentos = Column(Integer, nullable=False, default=0)

    __table_args__ = (
        CheckConstraint("saldo_devedor >= 0", name="ck_saldo_nao_negativo"),
    )

    consultas = relationship("Consulta", back_populates="paciente")
    historico = relationship(
        "HistoricoProcedimento", back_populates="paciente",
        cascade="all, delete-orphan", order_by="desc(HistoricoProcedimento.hist_id)",
    )
    anexos = relationship(
        "Anexo", back_populates="paciente", cascade="all, delete-orphan"
    )


class Consulta(Base):
    __tablename__ = "consultas"

    consulta_id = Column(Integer, primary_key=True, index=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.paciente_id"), nullable=False)
    func_id = Column(Integer, ForeignKey("funcionarios.func_id"), nullable=False)
    data_hora = Column(DateTime, nullable=False, default=datetime.utcnow)
    procedimento = Column(String(50), nullable=False)
    dentista = Column(String(100), nullable=False)
    valor = Column(Numeric(10, 2), nullable=False)
    status = Column(String(15), nullable=False, default="agendada")

    __table_args__ = (
        CheckConstraint("valor > 0", name="ck_valor_positivo"),
        CheckConstraint(
            "status IN ('agendada','finalizada','cancelada')", name="ck_status"
        ),
    )

    paciente = relationship("Paciente", back_populates="consultas")
    funcionario = relationship("Funcionario", back_populates="consultas")


class HistoricoProcedimento(Base):
    __tablename__ = "historico_procedimentos"

    hist_id = Column(Integer, primary_key=True, index=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.paciente_id"), nullable=False)
    data = Column(String(10), nullable=False)
    servico = Column(String(100), nullable=False)
    dentista = Column(String(100), nullable=False)
    valor = Column(Numeric(10, 2), nullable=False, default=0)

    paciente = relationship("Paciente", back_populates="historico")


class Anexo(Base):
    __tablename__ = "anexos"

    anexo_id = Column(Integer, primary_key=True, index=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.paciente_id"), nullable=False)
    categoria = Column(String(20), nullable=False)   # raio_x | documentos | contratuais
    nome = Column(String(255), nullable=False)
    kb = Column(Numeric(10, 1), nullable=False, default=0)

    __table_args__ = (
        CheckConstraint(
            "categoria IN ('raio_x','documentos','contratuais')", name="ck_categoria"
        ),
    )

    paciente = relationship("Paciente", back_populates="anexos")
