"""Funções de acesso a dados (queries) e regras de negócio que tocam o banco."""
import hashlib
from datetime import datetime

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

import models
import schemas


# ---------- util ----------
def hash_senha(senha: str) -> str:
    """Hash simples (SHA-256), apenas para fins didáticos do trabalho."""
    return hashlib.sha256(senha.encode()).hexdigest()


# ---------- autenticação ----------
def autenticar(db: Session, email: str, senha: str):
    f = db.query(models.Funcionario).filter(models.Funcionario.email == email).first()
    if f and f.senha_hash == hash_senha(senha):
        return f
    return None


def listar_funcionarios(db: Session):
    return db.query(models.Funcionario).order_by(models.Funcionario.nome).all()


# ---------- pacientes ----------
def listar_pacientes(db: Session, busca: str | None = None):
    q = db.query(models.Paciente)
    if busca:
        like = f"%{busca}%"
        q = q.filter(or_(models.Paciente.nome.ilike(like), models.Paciente.cpf.ilike(like)))
    return q.order_by(models.Paciente.nome).all()


def obter_paciente(db: Session, paciente_id: int):
    return (
        db.query(models.Paciente)
        .filter(models.Paciente.paciente_id == paciente_id)
        .first()
    )


def cpf_existe(db: Session, cpf: str) -> bool:
    return db.query(models.Paciente).filter(models.Paciente.cpf == cpf).first() is not None


def criar_paciente(db: Session, dados: schemas.PacienteCriar):
    novo = models.Paciente(**dados.model_dump())
    db.add(novo)
    db.commit()
    db.refresh(novo)
    # registra um primeiro item de histórico, como fazia o protótipo
    if dados.procedimento:
        db.add(models.HistoricoProcedimento(
            paciente_id=novo.paciente_id,
            data=dados.ultima_consulta or "",
            servico=dados.procedimento,
            dentista=dados.dentista or "",
            valor=0,
        ))
        db.commit()
    return novo


def editar_paciente(db: Session, paciente_id: int, dados: schemas.PacienteEditar):
    pac = obter_paciente(db, paciente_id)
    if not pac:
        return None
    for campo, valor in dados.model_dump(exclude_none=True).items():
        setattr(pac, campo, valor)
    db.commit()
    db.refresh(pac)
    return pac


# ---------- histórico ----------
def historico_paciente(db: Session, paciente_id: int):
    return (
        db.query(models.HistoricoProcedimento)
        .filter(models.HistoricoProcedimento.paciente_id == paciente_id)
        .order_by(models.HistoricoProcedimento.hist_id.desc())
        .all()
    )


# ---------- anexos ----------
def anexos_paciente(db: Session, paciente_id: int):
    return (
        db.query(models.Anexo)
        .filter(models.Anexo.paciente_id == paciente_id)
        .all()
    )


def adicionar_anexo(db: Session, paciente_id: int, dados: schemas.AnexoCriar):
    a = models.Anexo(paciente_id=paciente_id, **dados.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


# ---------- consultas ----------
def listar_consultas(db: Session, inicio=None, fim=None):
    q = db.query(models.Consulta)
    if inicio:
        q = q.filter(models.Consulta.data_hora >= inicio)
    if fim:
        q = q.filter(models.Consulta.data_hora <= fim)
    return q.order_by(models.Consulta.data_hora).all()


def horario_ocupado(db: Session, func_id: int, data_hora) -> bool:
    """REQ05: impede dois pacientes no mesmo horário com o mesmo dentista."""
    return (
        db.query(models.Consulta)
        .filter(
            models.Consulta.func_id == func_id,
            models.Consulta.data_hora == data_hora,
            models.Consulta.status.in_(["agendada", "finalizada"]),
        )
        .first()
        is not None
    )


def criar_consulta(db: Session, dados: schemas.ConsultaCriar):
    nova = models.Consulta(**dados.model_dump())
    db.add(nova)
    db.commit()
    db.refresh(nova)
    return nova


def atualizar_status_consulta(db: Session, consulta_id: int, status: str):
    c = (
        db.query(models.Consulta)
        .filter(models.Consulta.consulta_id == consulta_id)
        .first()
    )
    if not c:
        return None
    if c.status != "agendada":
        return c  # só altera se estava agendada
    c.status = status
    # Ao finalizar, atualiza o financeiro e o histórico do paciente
    # (espelha _agenda_aplicar_finalizada do protótipo).
    if status == "finalizada":
        pac = obter_paciente(db, c.paciente_id)
        if pac:
            d_str = c.data_hora.strftime("%d/%m/%Y")
            pac.total_faturado = float(pac.total_faturado) + float(c.valor)
            pac.saldo_devedor = float(pac.saldo_devedor) + float(c.valor)
            pac.num_atendimentos = pac.num_atendimentos + 1
            pac.ultima_consulta = d_str
            pac.procedimento = c.procedimento
            pac.dentista = c.dentista
            db.add(models.HistoricoProcedimento(
                paciente_id=pac.paciente_id, data=d_str, servico=c.procedimento,
                dentista=c.dentista, valor=float(c.valor),
            ))
    db.commit()
    db.refresh(c)
    return c


# ---------- consultas analíticas (item 8.3) ----------
def faturamento_por_dentista(db: Session):
    return (
        db.query(
            models.Funcionario.nome.label("dentista"),
            func.count(models.Consulta.consulta_id).label("total_consultas"),
            func.coalesce(func.sum(models.Consulta.valor), 0).label("faturamento"),
        )
        .join(models.Consulta, models.Funcionario.func_id == models.Consulta.func_id)
        .filter(models.Consulta.status == "finalizada")
        .group_by(models.Funcionario.nome)
        .order_by(func.sum(models.Consulta.valor).desc())
        .all()
    )
