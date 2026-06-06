"""Camada de dados do frontend.

Faz a ponte entre o backend (JSON da API) e as estruturas que a interface
herdada do Ciclo 1 espera:
  - pacientes: DataFrame com colunas em português ("id", "Nome", "CPF", ...)
  - consultas: lista de dicts com "data" (date), "hora" (str), "paciente_id", ...
  - historico: dict {paciente_id: [ {data, servico, dentista, valor} ]}
  - anexos: dict {paciente_id: {raio_x: [...], documentos: [...], contratuais: [...]}}

Assim, a maior parte do código de tela do Ciclo 1 continua igual; só trocamos
de onde os dados vêm (antes era st.session_state, agora é a API).
"""
from datetime import date, datetime

import pandas as pd

import api_client as api

# Mapeamento entre as colunas do DataFrame (interface) e os campos da API.
_API_PARA_DF = {
    "paciente_id": "id",
    "nome": "Nome",
    "cpf": "CPF",
    "telefone": "Telefone",
    "ultima_consulta": "Última Consulta",
    "procedimento": "Procedimento",
    "dentista": "Dentista",
    "anamnese": "AnamneseResumo",
    "primeiro_atendimento": "PrimeiroAtendimento",
    "saldo_devedor": "SaldoDevedor",
    "total_faturado": "TotalFaturado",
    "num_atendimentos": "NumAtendimentos",
    "alerta_retorno": "AlertaRetorno",
}
_DF_PARA_API = {v: k for k, v in _API_PARA_DF.items()}

_COLUNAS_DF = list(_API_PARA_DF.values())


# ---------- pacientes ----------
def carregar_pacientes_df() -> pd.DataFrame:
    pacientes = api.listar_pacientes()
    linhas = []
    for p in pacientes:
        linha = {df_col: p.get(api_col) for api_col, df_col in _API_PARA_DF.items()}
        linhas.append(linha)
    if not linhas:
        return pd.DataFrame(columns=_COLUNAS_DF)
    return pd.DataFrame(linhas)[_COLUNAS_DF]


def criar_paciente(payload_df: dict) -> dict:
    """Recebe um dict com chaves no formato do DataFrame e envia para a API."""
    payload = {}
    for df_col, valor in payload_df.items():
        api_col = _DF_PARA_API.get(df_col)
        if api_col:
            payload[api_col] = valor
    return api.cadastrar_paciente(payload)


def editar_paciente(paciente_id: int, campos_df: dict) -> dict:
    payload = {}
    for df_col, valor in campos_df.items():
        api_col = _DF_PARA_API.get(df_col)
        if api_col:
            payload[api_col] = valor
    return api.editar_paciente(paciente_id, payload)


# ---------- histórico ----------
def historico_de(paciente_id: int) -> list[dict]:
    return api.historico_paciente(paciente_id)


# ---------- anexos ----------
def anexos_de(paciente_id: int) -> dict:
    bruto = api.anexos_paciente(paciente_id)
    out = {"raio_x": [], "documentos": [], "contratuais": []}
    for a in bruto:
        out.setdefault(a["categoria"], []).append({"nome": a["nome"], "kb": a["kb"]})
    return out


def registrar_anexo(paciente_id: int, categoria: str, nome: str, kb: float) -> None:
    api.adicionar_anexo(paciente_id, categoria, nome, kb)


# ---------- consultas ----------
def carregar_consultas() -> list[dict]:
    """Converte as consultas da API para o formato da agenda do Ciclo 1."""
    consultas = api.listar_consultas()
    out = []
    for c in consultas:
        dt = datetime.fromisoformat(c["data_hora"])
        out.append({
            "id": c["consulta_id"],
            "data": dt.date(),
            "hora": dt.strftime("%H:%M"),
            "paciente_id": c["paciente_id"],
            "func_id": c["func_id"],
            "procedimento": c["procedimento"],
            "dentista": c["dentista"],
            "valor": float(c["valor"]),
            "status": c["status"],
        })
    return out


def agendar_consulta(dia: date, hora: str, paciente_id: int, func_id: int,
                     procedimento: str, dentista: str, valor: float) -> dict:
    h, m = hora.split(":")
    data_hora = datetime(dia.year, dia.month, dia.day, int(h), int(m)).isoformat()
    return api.agendar_consulta({
        "paciente_id": paciente_id, "func_id": func_id, "data_hora": data_hora,
        "procedimento": procedimento, "dentista": dentista, "valor": valor,
    })


def finalizar_consulta(consulta_id: int) -> dict:
    return api.atualizar_consulta(consulta_id, "finalizada")


def cancelar_consulta(consulta_id: int) -> dict:
    return api.atualizar_consulta(consulta_id, "cancelada")


# ---------- funcionários (dentistas) ----------
def dentistas() -> list[dict]:
    """Retorna [{func_id, nome}] apenas dos dentistas, para os seletores."""
    return [f for f in api.listar_funcionarios() if f["papel"] == "dentista"]


def func_id_por_nome(nome: str) -> int | None:
    for f in api.listar_funcionarios():
        if f["nome"] == nome:
            return f["func_id"]
    return None
