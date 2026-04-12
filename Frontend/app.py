"""
Dashboard clínica odontológica — Streamlit + Plotly.
Execute: streamlit run app.py
"""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# -----------------------------------------------------------------------------
# Configuração da página
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Clínica Odontológica",
    page_icon="🦷",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Estilo leve (tipografia e cores da clínica)
st.markdown(
    """
    <style>
    :root {
        --clinic-primary: #0d6e6e;
        --clinic-accent: #14b8a6;
        --clinic-muted: #64748b;
        --clinic-bg: #f8fafc;
    }
    html, body, [class*="css"] { font-family: 'Segoe UI', system-ui, sans-serif; }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #0f766e 0%, #0d4f4a 100%); }
    [data-testid="stSidebar"] * { color: #f0fdfa !important; }
    [data-testid="stSidebar"] .stRadio label { font-weight: 500; }
    div[data-testid="stMetricValue"] { font-size: 1.75rem; }
    .block-container { padding-top: 1.5rem; max-width: 1200px; }
    </style>
    """,
    unsafe_allow_html=True,
)


def seed_for(d: date) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def mock_day_stats(ref: date) -> dict:
    """Gera números determinísticos: marcadas = realizadas + faltas + pendentes."""
    s = seed_for(ref) % 997
    marcadas = 12 + (s % 9)
    faltas = 1 + (s % 4)
    pendentes = 1 + ((s // 3) % 5)
    realizadas = marcadas - faltas - pendentes
    if realizadas < 0:
        realizadas = 0
        pendentes = max(0, marcadas - faltas)
    return {
        "marcadas": marcadas,
        "realizadas": realizadas,
        "pendentes": pendentes,
        "faltas": faltas,
    }


def mock_month_series(year: int, month: int) -> pd.DataFrame:
    _, last_day = calendar.monthrange(year, month)
    rows = []
    for day in range(1, last_day + 1):
        d = date(year, month, day)
        stt = mock_day_stats(d)
        rows.append({"dia": day, "data": d, "realizadas": stt["realizadas"]})
    return pd.DataFrame(rows)


def mock_next_day_appointments(ref: date, n: int = 5) -> pd.DataFrame:
    """Próximas consultas do dia seguinte a `ref`."""
    next_d = ref + timedelta(days=1)
    horarios = ["08:00", "08:45", "09:30", "10:15", "11:00", "14:00", "15:30", "16:45"]
    nomes = [
        "Ana Costa",
        "Bruno Silva",
        "Carla Mendes",
        "Daniel Rocha",
        "Elena Prado",
        "Felipe Amaral",
        "Gisele Nunes",
    ]
    s = seed_for(next_d)
    picks = min(n, len(horarios))
    data = []
    for i in range(picks):
        idx = (s + i * 3) % len(horarios)
        ni = (s + i * 5) % len(nomes)
        proc = ["Limpeza", "Restauração", "Avaliação", "Canal", "Extração"][(s + i) % 5]
        data.append(
            {
                "Data": next_d.strftime("%d/%m/%Y"),
                "Horário": horarios[idx],
                "Paciente": nomes[ni],
                "Procedimento": proc,
            }
        )
    return pd.DataFrame(data)


def fig_linha_mes(df_mes: pd.DataFrame, total_mes: int) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df_mes["dia"],
            y=df_mes["realizadas"],
            mode="lines+markers",
            name="Realizadas",
            line=dict(color="#0d9488", width=2.5),
            marker=dict(size=7, color="#0f766e"),
            fill="tozeroy",
            fillcolor="rgba(20, 184, 166, 0.12)",
        )
    )
    fig.update_layout(
        title=dict(
            text=f"Consultas realizadas por dia no mês <span style='font-size:13px;color:#64748b'>(total no mês: {total_mes})</span>",
            font=dict(size=15),
        ),
        height=320,
        margin=dict(l=40, r=24, t=56, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(248,250,252,0.9)",
        xaxis_title="Dia",
        yaxis_title="Quantidade",
        showlegend=False,
        hovermode="x unified",
    )
    fig.update_xaxes(dtick=1, gridcolor="#e2e8f0")
    fig.update_yaxes(gridcolor="#e2e8f0", rangemode="tozero")
    return fig


def fig_barras_dia(realizadas: int, faltas: int) -> go.Figure:
    fig = go.Figure(
        data=[
            go.Bar(
                x=["Realizadas", "Faltas"],
                y=[realizadas, faltas],
                marker_color=["#14b8a6", "#f97316"],
                text=[str(realizadas), str(faltas)],
                textposition="outside",
            )
        ]
    )
    fig.update_layout(
        title="Hoje: realizadas × faltas",
        height=280,
        margin=dict(l=40, r=24, t=48, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(248,250,252,0.9)",
        yaxis_title="Quantidade",
        showlegend=False,
    )
    fig.update_yaxes(gridcolor="#e2e8f0", rangemode="tozero")
    return fig


PROCEDIMENTOS_PADRAO = (
    "Limpeza",
    "Restauração",
    "Avaliação",
    "Canal",
    "Extração",
    "Clareamento",
    "Prótese",
)

DENTISTAS_PADRAO = (
    "Dra. Helena Monteiro",
    "Dr. Miguel Andrade",
    "Dra. Paula Ribeiro",
    "Dr. Ricardo Souza",
)

_PACIENTES_COLUNAS = [
    "id",
    "Nome",
    "CPF",
    "Telefone",
    "Última Consulta",
    "Procedimento",
    "Dentista",
    "AnamneseResumo",
    "PrimeiroAtendimento",
    "SaldoDevedor",
    "TotalFaturado",
    "NumAtendimentos",
    "AlertaRetorno",
]


def _pacientes_mock_inicial() -> pd.DataFrame:
    """10 pacientes fictícios; «TotalFaturado» simula receita acumulada na clínica."""
    return pd.DataFrame(
        [
            {
                "id": 1,
                "Nome": "Ana Costa",
                "CPF": "123.456.789-09",
                "Telefone": "(11) 98765-4321",
                "Última Consulta": "10/03/2026",
                "Procedimento": "Limpeza",
                "Dentista": "Dra. Helena Monteiro",
                "AnamneseResumo": "Sem alergias medicamentosas. Hipertensão controlada (losartana).",
                "PrimeiroAtendimento": "14/08/2024",
                "SaldoDevedor": 0.0,
                "TotalFaturado": 2840.0,
                "NumAtendimentos": 8,
                "AlertaRetorno": "Próxima profilaxia sugerida até 10/09/2026.",
            },
            {
                "id": 2,
                "Nome": "Bruno Silva",
                "CPF": "234.567.890-10",
                "Telefone": "(21) 97654-3210",
                "Última Consulta": "09/03/2026",
                "Procedimento": "Restauração",
                "Dentista": "Dr. Miguel Andrade",
                "AnamneseResumo": "Alergia à penicilina. Diabete tipo 2 (uso de metformina).",
                "PrimeiroAtendimento": "03/02/2025",
                "SaldoDevedor": 350.0,
                "TotalFaturado": 5120.0,
                "NumAtendimentos": 11,
                "AlertaRetorno": "Retorno para avaliação da restauração em 20–30 dias.",
            },
            {
                "id": 3,
                "Nome": "Carla Mendes",
                "CPF": "345.678.901-21",
                "Telefone": "(31) 96543-2109",
                "Última Consulta": "11/03/2026",
                "Procedimento": "Avaliação",
                "Dentista": "Dra. Paula Ribeiro",
                "AnamneseResumo": "Nega alergias. Ansiedade leve; prefere explicação detalhada dos passos.",
                "PrimeiroAtendimento": "22/11/2025",
                "SaldoDevedor": 120.0,
                "TotalFaturado": 980.0,
                "NumAtendimentos": 4,
                "AlertaRetorno": "Agendar início de tratamento ortodôntico após aprovação do orçamento.",
            },
            {
                "id": 4,
                "Nome": "Daniel Rocha",
                "CPF": "456.789.012-32",
                "Telefone": "(41) 95432-1098",
                "Última Consulta": "08/03/2026",
                "Procedimento": "Canal",
                "Dentista": "Dr. Ricardo Souza",
                "AnamneseResumo": "Bruxismo relatado. Sem alergias conhecidas.",
                "PrimeiroAtendimento": "07/01/2026",
                "SaldoDevedor": 890.0,
                "TotalFaturado": 3200.0,
                "NumAtendimentos": 5,
                "AlertaRetorno": "Concluir tratamento de canal — próxima sessão em até 15 dias.",
            },
            {
                "id": 5,
                "Nome": "Elena Prado",
                "CPF": "567.890.123-43",
                "Telefone": "(51) 94321-0987",
                "Última Consulta": "07/03/2026",
                "Procedimento": "Extração",
                "Dentista": "Dra. Helena Monteiro",
                "AnamneseResumo": "Uso de anticoagulante — comunicar sempre antes de procedimentos.",
                "PrimeiroAtendimento": "19/05/2025",
                "SaldoDevedor": 0.0,
                "TotalFaturado": 1750.0,
                "NumAtendimentos": 6,
                "AlertaRetorno": "Avaliar cicatrização em 7 dias; discutir substituição do elemento.",
            },
            {
                "id": 6,
                "Nome": "Felipe Amaral",
                "CPF": "678.901.234-54",
                "Telefone": "(61) 93210-9876",
                "Última Consulta": "05/03/2026",
                "Procedimento": "Clareamento",
                "Dentista": "Dra. Paula Ribeiro",
                "AnamneseResumo": "Sensibilidade dentária moderada. Sem outras comorbidades.",
                "PrimeiroAtendimento": "30/09/2025",
                "SaldoDevedor": 200.0,
                "TotalFaturado": 2400.0,
                "NumAtendimentos": 7,
                "AlertaRetorno": "Sessão de revisão do clareamento sugerida em 30 dias.",
            },
            {
                "id": 7,
                "Nome": "Gisele Nunes",
                "CPF": "789.012.345-65",
                "Telefone": "(71) 92109-8765",
                "Última Consulta": "12/03/2026",
                "Procedimento": "Prótese",
                "Dentista": "Dr. Miguel Andrade",
                "AnamneseResumo": "Alergia a látex (luvas sem látex). Hipotireoidismo em uso de levotiroxina.",
                "PrimeiroAtendimento": "11/12/2025",
                "SaldoDevedor": 1200.0,
                "TotalFaturado": 6800.0,
                "NumAtendimentos": 9,
                "AlertaRetorno": "Prova da prótese marcada — confirmar encaixe e cor.",
            },
            {
                "id": 8,
                "Nome": "Henrique Dias",
                "CPF": "890.123.456-76",
                "Telefone": "(81) 91098-7654",
                "Última Consulta": "06/03/2026",
                "Procedimento": "Limpeza",
                "Dentista": "Dra. Helena Monteiro",
                "AnamneseResumo": "Tabagista (10 anos). Orientado sobre riscos periodontais.",
                "PrimeiroAtendimento": "18/04/2025",
                "SaldoDevedor": 0.0,
                "TotalFaturado": 1320.0,
                "NumAtendimentos": 5,
                "AlertaRetorno": "Retorno preventivo (limpeza) sugerido em 6 meses — até 06/09/2026.",
            },
            {
                "id": 9,
                "Nome": "Isabela Freitas",
                "CPF": "901.234.567-87",
                "Telefone": "(85) 90987-6543",
                "Última Consulta": "04/03/2026",
                "Procedimento": "Avaliação",
                "Dentista": "Dr. Ricardo Souza",
                "AnamneseResumo": "Gestante (2º trimestre) — priorizar emergências e evitar RX sem necessidade.",
                "PrimeiroAtendimento": "04/03/2026",
                "SaldoDevedor": 80.0,
                "TotalFaturado": 220.0,
                "NumAtendimentos": 1,
                "AlertaRetorno": "Reavaliação pós-parto para planejamento completo.",
            },
            {
                "id": 10,
                "Nome": "João Pedro Mota",
                "CPF": "012.345.678-98",
                "Telefone": "(92) 89876-5432",
                "Última Consulta": "02/03/2026",
                "Procedimento": "Restauração",
                "Dentista": "Dra. Paula Ribeiro",
                "AnamneseResumo": "Criança 11 anos; asma leve (trazer bombinha no dia da consulta).",
                "PrimeiroAtendimento": "15/06/2024",
                "SaldoDevedor": 0.0,
                "TotalFaturado": 1980.0,
                "NumAtendimentos": 10,
                "AlertaRetorno": "Manter higiene de aparelho; retorno em 45 dias.",
            },
        ]
    )


def _historico_procedimentos_inicial() -> dict[int, list[dict[str, str | float]]]:
    return {
        1: [
            {"data": "10/03/2026", "servico": "Limpeza", "dentista": "Dra. Helena Monteiro", "valor": 280.0},
            {"data": "02/12/2025", "servico": "Avaliação", "dentista": "Dr. Miguel Andrade", "valor": 150.0},
            {"data": "18/08/2025", "servico": "Restauração", "dentista": "Dra. Helena Monteiro", "valor": 420.0},
        ],
        2: [
            {"data": "09/03/2026", "servico": "Restauração", "dentista": "Dr. Miguel Andrade", "valor": 380.0},
            {"data": "15/01/2026", "servico": "Canal", "dentista": "Dr. Ricardo Souza", "valor": 1200.0},
            {"data": "03/11/2025", "servico": "Limpeza", "dentista": "Dra. Helena Monteiro", "valor": 260.0},
        ],
        3: [
            {"data": "11/03/2026", "servico": "Avaliação", "dentista": "Dra. Paula Ribeiro", "valor": 180.0},
            {"data": "05/01/2026", "servico": "Radiografia panorâmica", "dentista": "Dra. Paula Ribeiro", "valor": 220.0},
        ],
        4: [
            {"data": "08/03/2026", "servico": "Canal (sessão 2)", "dentista": "Dr. Ricardo Souza", "valor": 650.0},
            {"data": "28/02/2026", "servico": "Canal (sessão 1)", "dentista": "Dr. Ricardo Souza", "valor": 700.0},
        ],
        5: [
            {"data": "07/03/2026", "servico": "Extração", "dentista": "Dra. Helena Monteiro", "valor": 320.0},
            {"data": "12/11/2025", "servico": "Limpeza", "dentista": "Dra. Helena Monteiro", "valor": 270.0},
        ],
        6: [
            {"data": "05/03/2026", "servico": "Clareamento (sessão)", "dentista": "Dra. Paula Ribeiro", "valor": 450.0},
            {"data": "10/02/2026", "servico": "Limpeza", "dentista": "Dra. Helena Monteiro", "valor": 280.0},
        ],
        7: [
            {"data": "12/03/2026", "servico": "Prótese (moldagem)", "dentista": "Dr. Miguel Andrade", "valor": 900.0},
            {"data": "20/02/2026", "servico": "Preparo", "dentista": "Dr. Miguel Andrade", "valor": 1100.0},
            {"data": "02/01/2026", "servico": "Avaliação", "dentista": "Dr. Miguel Andrade", "valor": 200.0},
        ],
        8: [
            {"data": "06/03/2026", "servico": "Limpeza", "dentista": "Dra. Helena Monteiro", "valor": 290.0},
            {"data": "08/11/2025", "servico": "Restauração", "dentista": "Dr. Miguel Andrade", "valor": 360.0},
        ],
        9: [
            {"data": "04/03/2026", "servico": "Avaliação gestante", "dentista": "Dr. Ricardo Souza", "valor": 220.0},
        ],
        10: [
            {"data": "02/03/2026", "servico": "Restauração", "dentista": "Dra. Paula Ribeiro", "valor": 310.0},
            {"data": "19/12/2025", "servico": "Aplicação de flúor", "dentista": "Dra. Paula Ribeiro", "valor": 120.0},
            {"data": "03/10/2025", "servico": "Limpeza", "dentista": "Dra. Helena Monteiro", "valor": 250.0},
        ],
    }


def init_pacientes_state() -> None:
    if "pacientes_df" not in st.session_state:
        st.session_state.pacientes_df = _pacientes_mock_inicial()
    else:
        faltando = [c for c in _PACIENTES_COLUNAS if c not in st.session_state.pacientes_df.columns]
        if faltando:
            st.session_state.pacientes_df = _pacientes_mock_inicial()
            st.session_state.paciente_historico = _historico_procedimentos_inicial()
            st.session_state.paciente_arquivos = {}
            st.session_state.paciente_next_id = int(st.session_state.pacientes_df["id"].max()) + 1
    if "paciente_next_id" not in st.session_state:
        st.session_state.paciente_next_id = int(st.session_state.pacientes_df["id"].max()) + 1
    if "pacientes_mostrar_novo" not in st.session_state:
        st.session_state.pacientes_mostrar_novo = False
    if "paciente_historico" not in st.session_state:
        st.session_state.paciente_historico = _historico_procedimentos_inicial()
    if "paciente_arquivos" not in st.session_state:
        st.session_state.paciente_arquivos = {}


def _ordenar_por_ultima_consulta(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["_dt"] = out["Última Consulta"].map(_parse_data_br)
    out = out.sort_values("_dt", ascending=False, na_position="last").drop(columns=["_dt"])
    return out.reset_index(drop=True)


def _ticket_medio_row(r: pd.Series) -> float:
    n = int(r.get("NumAtendimentos") or 0)
    if n <= 0:
        return 0.0
    return float(r.get("TotalFaturado") or 0.0) / n


def _pacientes_df_exibicao(view: pd.DataFrame) -> pd.DataFrame:
    v = view.copy()
    v["Ticket médio"] = v.apply(_ticket_medio_row, axis=1)
    cols_map = {
        "Nome": "Nome",
        "CPF": "CPF",
        "Telefone": "Telefone",
        "Última Consulta": "Última consulta",
        "Procedimento": "Último procedimento",
        "Dentista": "Dentista (último)",
        "SaldoDevedor": "Saldo devedor (R$)",
        "Ticket médio": "Ticket médio (R$)",
        "TotalFaturado": "Total faturado (R$)",
        "AlertaRetorno": "Alerta de retorno",
    }
    tab = v[[c for c in cols_map if c in v.columns]].rename(columns=cols_map)
    return tab


def _garantir_anexos_paciente(pid: int) -> dict:
    st.session_state.paciente_arquivos.setdefault(
        pid, {"raio_x": [], "documentos": [], "contratuais": []}
    )
    return st.session_state.paciente_arquivos[pid]


def _registrar_uploads(pid: int, categoria: str, files: object) -> None:
    if files is None:
        return
    if not isinstance(files, list):
        files = [files]
    if len(files) == 0:
        return
    bucket = _garantir_anexos_paciente(pid)
    alvo = bucket.setdefault(categoria, [])
    for f in files:
        data = f.getvalue()
        alvo.append(
            {
                "nome": f.name,
                "tipo": getattr(f, "type", "") or "",
                "kb": round(len(data) / 1024, 1),
            }
        )


def _parse_data_br(s: str) -> date | None:
    s = (s or "").strip()
    if not s:
        return None
    try:
        return datetime.strptime(s, "%d/%m/%Y").date()
    except ValueError:
        return None


def _fmt_data_br(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _parse_hora(s: str) -> tuple[int, int]:
    p = (s or "08:00").strip().split(":")
    h = int(p[0]) if p else 8
    m = int(p[1]) if len(p) > 1 else 0
    return h, m


def _horarios_agenda_slots() -> list[str]:
    """Faixas de 30 min, 08:00–17:30."""
    out: list[str] = []
    t = datetime(2000, 1, 1, 8, 0)
    fim = datetime(2000, 1, 1, 17, 31)
    while t < fim:
        out.append(t.strftime("%H:%M"))
        t += timedelta(minutes=30)
    return out


HORARIOS_AGENDA = _horarios_agenda_slots()

DIAS_SEMANA_PT = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")


def _segunda_da_semana(d: date) -> date:
    return d - timedelta(days=d.weekday())


def init_agenda_state() -> None:
    if "agenda_consultas" not in st.session_state:
        st.session_state.agenda_consultas = _agenda_seed_consultas()
    if "agenda_next_id" not in st.session_state:
        st.session_state.agenda_next_id = max((c["id"] for c in st.session_state.agenda_consultas), default=0) + 1
    if "agenda_consulta_selecionada" not in st.session_state:
        st.session_state.agenda_consulta_selecionada = None


def _agenda_seed_consultas() -> list[dict]:
    """Consultas iniciais na semana corrente (dados fictícios)."""
    hoje = date.today()
    seg = _segunda_da_semana(hoje)
    return [
        {
            "id": 1,
            "data": seg,
            "hora": "08:00",
            "paciente_id": 1,
            "procedimento": "Limpeza",
            "dentista": "Dra. Helena Monteiro",
            "valor": 280.0,
            "status": "agendada",
        },
        {
            "id": 2,
            "data": seg,
            "hora": "09:30",
            "paciente_id": 2,
            "procedimento": "Restauração",
            "dentista": "Dr. Miguel Andrade",
            "valor": 380.0,
            "status": "agendada",
        },
        {
            "id": 3,
            "data": seg + timedelta(days=1),
            "hora": "10:00",
            "paciente_id": 3,
            "procedimento": "Avaliação",
            "dentista": "Dra. Paula Ribeiro",
            "valor": 180.0,
            "status": "finalizada",
        },
        {
            "id": 4,
            "data": seg + timedelta(days=1),
            "hora": "14:30",
            "paciente_id": 4,
            "procedimento": "Canal",
            "dentista": "Dr. Ricardo Souza",
            "valor": 650.0,
            "status": "agendada",
        },
        {
            "id": 5,
            "data": seg + timedelta(days=2),
            "hora": "08:30",
            "paciente_id": 5,
            "procedimento": "Extração",
            "dentista": "Dra. Helena Monteiro",
            "valor": 320.0,
            "status": "cancelada",
        },
        {
            "id": 6,
            "data": seg + timedelta(days=2),
            "hora": "11:00",
            "paciente_id": 6,
            "procedimento": "Clareamento",
            "dentista": "Dra. Paula Ribeiro",
            "valor": 450.0,
            "status": "agendada",
        },
        {
            "id": 7,
            "data": seg + timedelta(days=3),
            "hora": "09:00",
            "paciente_id": 7,
            "procedimento": "Prótese",
            "dentista": "Dr. Miguel Andrade",
            "valor": 900.0,
            "status": "agendada",
        },
        {
            "id": 8,
            "data": seg + timedelta(days=4),
            "hora": "15:00",
            "paciente_id": 8,
            "procedimento": "Limpeza",
            "dentista": "Dra. Helena Monteiro",
            "valor": 290.0,
            "status": "finalizada",
        },
        {
            "id": 9,
            "data": hoje,
            "hora": "10:30",
            "paciente_id": 9,
            "procedimento": "Avaliação",
            "dentista": "Dr. Ricardo Souza",
            "valor": 220.0,
            "status": "agendada",
        },
        {
            "id": 10,
            "data": hoje,
            "hora": "14:00",
            "paciente_id": 10,
            "procedimento": "Restauração",
            "dentista": "Dra. Paula Ribeiro",
            "valor": 310.0,
            "status": "agendada",
        },
    ]


def _consulta_ocupando_slot(consultas: list[dict], dia: date, hora: str) -> dict | None:
    for c in consultas:
        if c["data"] == dia and c["hora"] == hora and c["status"] in ("agendada", "finalizada"):
            return c
    return None


def _consultas_dia_ordenadas(consultas: list[dict], dia: date) -> list[dict]:
    do_dia = [c for c in consultas if c["data"] == dia]
    do_dia.sort(key=lambda x: (_parse_hora(x["hora"])[0], _parse_hora(x["hora"])[1]))
    return do_dia


def stats_agenda_para_dashboard(d: date, consultas: list[dict]) -> dict[str, int]:
    """Métricas do dia para a guia Início (ligadas à agenda)."""
    do_dia = [c for c in consultas if c["data"] == d]
    marcadas = sum(1 for c in do_dia if c["status"] in ("agendada", "finalizada", "cancelada"))
    realizadas = sum(1 for c in do_dia if c["status"] == "finalizada")
    canceladas = sum(1 for c in do_dia if c["status"] == "cancelada")
    pendentes = sum(1 for c in do_dia if c["status"] == "agendada")
    return {
        "marcadas": marcadas,
        "realizadas": realizadas,
        "pendentes": pendentes,
        "faltas": canceladas,
    }


def df_mes_realizadas_de_agenda(year: int, month: int, consultas: list[dict]) -> pd.DataFrame:
    _, ultimo = calendar.monthrange(year, month)
    rows = []
    for dia in range(1, ultimo + 1):
        d = date(year, month, dia)
        n = sum(1 for c in consultas if c["data"] == d and c["status"] == "finalizada")
        rows.append({"dia": dia, "data": d, "realizadas": n})
    return pd.DataFrame(rows)


def _paciente_row_por_id(pid: int) -> pd.Series:
    df = st.session_state.pacientes_df
    m = df["id"] == pid
    return df.loc[m].iloc[0]


def _paciente_nome_por_id(pid: int) -> str:
    try:
        return str(_paciente_row_por_id(int(pid))["Nome"])
    except Exception:
        return f"Paciente #{pid}"


def _agenda_aplicar_finalizada(cid: int) -> None:
    consultas = st.session_state.agenda_consultas
    c = next((x for x in consultas if x["id"] == cid), None)
    if not c or c["status"] != "agendada":
        return
    c["status"] = "finalizada"
    pid = int(c["paciente_id"])
    valor = float(c["valor"])
    d_str = _fmt_data_br(c["data"])
    df = st.session_state.pacientes_df
    hit = df.index[df["id"] == pid]
    if len(hit) == 0:
        return
    i = int(hit[0])
    df.at[i, "TotalFaturado"] = float(df.at[i, "TotalFaturado"]) + valor
    df.at[i, "NumAtendimentos"] = int(df.at[i, "NumAtendimentos"]) + 1
    df.at[i, "Última Consulta"] = d_str
    df.at[i, "Procedimento"] = c["procedimento"]
    df.at[i, "Dentista"] = c["dentista"]
    df.at[i, "SaldoDevedor"] = float(df.at[i, "SaldoDevedor"]) + valor
    hist = st.session_state.paciente_historico.setdefault(pid, [])
    hist.insert(
        0,
        {
            "data": d_str,
            "servico": c["procedimento"],
            "dentista": c["dentista"],
            "valor": valor,
        },
    )


def _agenda_aplicar_cancelada(cid: int) -> None:
    for c in st.session_state.agenda_consultas:
        if c["id"] == cid and c["status"] == "agendada":
            c["status"] = "cancelada"
            break


def _proximas_consultas_agenda(apartir: date, consultas: list[dict], n: int) -> pd.DataFrame:
    futuras = [
        c
        for c in consultas
        if c["data"] >= apartir and c["status"] == "agendada"
    ]
    futuras.sort(key=lambda x: (x["data"], _parse_hora(x["hora"])))
    linhas = []
    for c in futuras[:n]:
        nome = _paciente_nome_por_id(int(c["paciente_id"]))
        linhas.append(
            {
                "Data": _fmt_data_br(c["data"]),
                "Horário": c["hora"],
                "Paciente": nome,
                "Procedimento": c["procedimento"],
            }
        )
    return pd.DataFrame(linhas)


def _consultas_dia_agenda(dia: date, consultas: list[dict]) -> pd.DataFrame:
    """Consultas agendadas para um dia específico."""
    linhas = []
    for c in _consultas_dia_ordenadas(consultas, dia):
        if c["status"] != "agendada":
            continue
        linhas.append(
            {
                "Data": _fmt_data_br(c["data"]),
                "Horário": c["hora"],
                "Paciente": _paciente_nome_por_id(int(c["paciente_id"])),
                "Procedimento": c["procedimento"],
            }
        )
    return pd.DataFrame(linhas)


# -----------------------------------------------------------------------------
# Sidebar — guias à esquerda
# -----------------------------------------------------------------------------
init_pacientes_state()
init_agenda_state()
st.sidebar.markdown("### 🦷 Clínica")
guia = st.sidebar.radio(
    " ",
    ("Início", "Pacientes", "Agendas"),
    label_visibility="collapsed",
)

# -----------------------------------------------------------------------------
# Conteúdo: Início
# -----------------------------------------------------------------------------
if guia == "Início":
    hoje = date.today()

    col_top_l, col_top_r = st.columns([3, 1])
    with col_top_l:
        st.markdown("## Painel do dia")
        st.caption("Visão operacional e acompanhamento das consultas.")
    with col_top_r:
        st.markdown("**Período**")
        c1, c2 = st.columns(2)
        with c1:
            inicio = st.date_input("De", value=hoje.replace(day=1), label_visibility="collapsed")
        with c2:
            fim = st.date_input("Até", value=hoje, label_visibility="collapsed")

    if inicio > fim:
        st.error("A data inicial não pode ser posterior à final.")
        st.stop()

    consultas_ag = st.session_state.agenda_consultas
    agendadas_hoje = sum(
        1 for c in consultas_ag if c["data"] == hoje and c["status"] == "agendada"
    )
    # Alerta: fila de espera / consultas a marcar (mock + agenda)
    esperando = (seed_for(hoje) % 5)
    a_marcar = max(0, (seed_for(hoje + timedelta(days=1)) % 4) - 1)
    if esperando > 0 or a_marcar > 0 or agendadas_hoje > 0:
        msg_parts = []
        if a_marcar > 0:
            msg_parts.append(f"**{a_marcar}** consulta(s) ainda precisam ser agendadas.")
        if esperando > 0:
            msg_parts.append(f"**{esperando}** paciente(s) em lista de espera.")
        if agendadas_hoje > 0:
            msg_parts.append(f"**{agendadas_hoje}** consulta(s) agendada(s) para hoje na agenda.")
        st.warning(" ".join(msg_parts) + " Verifique a agenda e entre em contato.")

    stats = stats_agenda_para_dashboard(hoje, consultas_ag)
    marcadas = stats["marcadas"]
    realizadas = stats["realizadas"]
    pendentes = stats["pendentes"]
    faltas = stats["faltas"]

    pct = (realizadas / marcadas * 100) if marcadas else 0.0

    st.caption(
        "Indicadores de **hoje** refletem a **Agenda** (marcadas = agendadas + finalizadas + canceladas; "
        "pendentes = ainda agendadas; realizadas = finalizadas; canceladas contam como «faltas/cancelamentos» no gráfico)."
    )
    m1, m2, m3 = st.columns(3)
    with m1:
        st.metric("Consultas marcadas (hoje)", marcadas)
    with m2:
        st.metric("Consultas realizadas", realizadas)
    with m3:
        st.metric("Consultas pendentes", pendentes)

    df_consultas_hoje = pd.DataFrame(
        [
            {"Indicador": "Consultas marcadas (hoje)", "Quantidade": int(marcadas)},
            {"Indicador": "Consultas realizadas (hoje)", "Quantidade": int(realizadas)},
            {"Indicador": "Consultas pendentes (hoje)", "Quantidade": int(pendentes)},
            {"Indicador": "Consultas canceladas (hoje)", "Quantidade": int(faltas)},
        ]
    )
    st.table(df_consultas_hoje)

    st.markdown("**Conclusão do dia**")
    st.progress(min(pct / 100.0, 1.0))
    st.caption(
        f"{pct:.0f}% das consultas previstas para hoje já foram **finalizadas**."
        if marcadas
        else "Nenhuma consulta registrada na agenda para hoje."
    )

    st.markdown("---")

    ano_m, mes_m = fim.year, fim.month
    df_mes = df_mes_realizadas_de_agenda(ano_m, mes_m, consultas_ag)
    total_mes = int(df_mes["realizadas"].sum())

    c_graf1, c_graf2 = st.columns(2)
    with c_graf1:
        st.plotly_chart(fig_linha_mes(df_mes, total_mes), use_container_width=True)
    with c_graf2:
        st.plotly_chart(fig_barras_dia(realizadas, faltas), use_container_width=True)

    st.markdown("### Consultas do dia seguinte")
    n_linhas = st.slider("Quantidade de linhas na tabela", 3, 5, 5, key="n_consultas")
    amanha = hoje + timedelta(days=1)
    df_prox = _consultas_dia_agenda(amanha, consultas_ag).head(n_linhas)
    if df_prox.empty:
        st.caption("Nenhuma consulta agendada para o dia seguinte na agenda.")
    else:
        st.dataframe(df_prox, use_container_width=True, hide_index=True)

    st.caption(
        f"Filtro de período selecionado (dia/mês/ano): {inicio.strftime('%d/%m/%Y')} — {fim.strftime('%d/%m/%Y')} "
        "(use para relatórios futuros ou exportação)."
    )

elif guia == "Pacientes":
    st.title("Pacientes")
    st.caption("Cadastro fictício em memória (recarregar a página restaura os dados iniciais).")

    df = st.session_state.pacientes_df.copy()
    row_busca, row_btn = st.columns([3, 1])
    with row_busca:
        busca = st.text_input(
            "Buscar por nome",
            placeholder="Digite parte do nome…",
            key="pac_busca_nome",
        )
    with row_btn:
        st.caption(" ")  # alinha o botão com o campo
        if st.button("Novo cadastro", type="primary", use_container_width=True):
            st.session_state.pacientes_mostrar_novo = True

    q = (busca or "").strip().lower()
    if q:
        mask = df["Nome"].str.lower().str.contains(q, na=False)
        view = df.loc[mask].copy()
    else:
        view = df.copy()

    view = _ordenar_por_ultima_consulta(view)

    if st.session_state.pacientes_mostrar_novo:
        st.markdown("##### Novo paciente")
        with st.form("form_novo_paciente", clear_on_submit=False):
            n_nome = st.text_input("Nome *")
            n_cpf = st.text_input("CPF")
            n_tel = st.text_input("Telefone")
            n_ult = st.date_input("Última consulta", value=date.today())
            n_proc = st.selectbox("Último procedimento", PROCEDIMENTOS_PADRAO)
            n_dent = st.selectbox("Dentista (último atendimento)", DENTISTAS_PADRAO)
            n_anam = st.text_area(
                "Anamnese (resumo: alergias, condições, medicamentos)",
                placeholder="Ex.: Alergia à penicilina; hipertensão controlada…",
            )
            n_pri = st.date_input("Data do primeiro atendimento", value=n_ult)
            c_fin1, c_fin2, c_fin3 = st.columns(3)
            with c_fin1:
                n_saldo = st.number_input("Saldo devedor (R$)", min_value=0.0, value=0.0, step=50.0)
            with c_fin2:
                n_total = st.number_input("Total faturado na clínica (R$)", min_value=0.0, value=0.0, step=100.0)
            with c_fin3:
                n_num = st.number_input("Nº de atendimentos", min_value=0, value=1, step=1)
            n_alerta = st.text_input(
                "Alerta de retorno",
                placeholder="Ex.: Retorno para limpeza em 6 meses…",
            )
            c_s, c_c = st.columns(2)
            salvar_novo = c_s.form_submit_button("Salvar cadastro", type="primary")
            cancel_novo = c_c.form_submit_button("Cancelar")

        if salvar_novo:
            if not (n_nome or "").strip():
                st.error("Informe o nome do paciente.")
            else:
                novo_id = int(st.session_state.paciente_next_id)
                novo = pd.DataFrame(
                    [
                        {
                            "id": novo_id,
                            "Nome": n_nome.strip(),
                            "CPF": (n_cpf or "").strip(),
                            "Telefone": (n_tel or "").strip(),
                            "Última Consulta": _fmt_data_br(n_ult),
                            "Procedimento": n_proc,
                            "Dentista": n_dent,
                            "AnamneseResumo": (n_anam or "").strip(),
                            "PrimeiroAtendimento": _fmt_data_br(n_pri),
                            "SaldoDevedor": float(n_saldo),
                            "TotalFaturado": float(n_total),
                            "NumAtendimentos": int(n_num),
                            "AlertaRetorno": (n_alerta or "").strip(),
                        }
                    ]
                )
                st.session_state.pacientes_df = pd.concat(
                    [st.session_state.pacientes_df, novo], ignore_index=True
                )
                st.session_state.paciente_next_id = novo_id + 1
                st.session_state.paciente_historico[novo_id] = [
                    {
                        "data": _fmt_data_br(n_ult),
                        "servico": n_proc,
                        "dentista": n_dent,
                        "valor": 0.0,
                    }
                ]
                _garantir_anexos_paciente(novo_id)
                st.session_state.pacientes_mostrar_novo = False
                st.toast("Paciente cadastrado.", icon="✅")
                st.rerun()
        if cancel_novo:
            st.session_state.pacientes_mostrar_novo = False
            st.rerun()

    st.markdown("##### Lista de pacientes")
    st.caption("Ordenado pela **última consulta** (mais recente primeiro).")
    exibir = _pacientes_df_exibicao(view)
    st.dataframe(
        exibir,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Saldo devedor (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
            "Ticket médio (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
            "Total faturado (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
        },
    )

    if not view.empty:
        st.markdown("**Editar paciente (atalho)**")
        for k in range(0, len(view), 3):
            chunk = view.iloc[k : k + 3]
            cols_b = st.columns(len(chunk))
            for j in range(len(chunk)):
                r = chunk.iloc[j]
                nome = str(r["Nome"])
                nome_curto = nome[:20] + ("…" if len(nome) > 20 else "")
                with cols_b[j]:
                    if st.button(
                        f"Editar · {nome_curto}",
                        key=f"qed_{int(r['id'])}",
                        use_container_width=True,
                    ):
                        st.session_state.pac_edit_select = int(r["id"])
                        st.rerun()

    st.markdown("---")
    st.markdown("##### Editar informações")
    if view.empty:
        st.info("Nenhum paciente na lista filtrada. Ajuste a busca ou cadastre um novo paciente.")
    else:
        ids = view["id"].astype(int).tolist()
        if st.session_state.get("pac_edit_select") not in ids:
            st.session_state.pac_edit_select = ids[0]

        def _label_pid(pid: int) -> str:
            row = view.loc[view["id"] == pid].iloc[0]
            return f"{row['Nome']} — CPF {row['CPF']}"

        paciente_id = st.selectbox(
            "Ou selecione na lista",
            options=ids,
            format_func=_label_pid,
            key="pac_edit_select",
        )
        row_full = st.session_state.pacientes_df.loc[
            st.session_state.pacientes_df["id"] == paciente_id
        ].iloc[0]

        pid = int(paciente_id)
        ticket = _ticket_medio_row(row_full)
        total_fat = float(row_full.get("TotalFaturado") or 0.0)
        saldo = float(row_full.get("SaldoDevedor") or 0.0)

        st.markdown(f"### Ficha: **{row_full['Nome']}**")

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Saldo devedor", f"R$ {saldo:,.2f}")
        with m2:
            st.metric(
                "Ticket médio",
                f"R$ {ticket:,.2f}",
                help="Total faturado ÷ número de atendimentos (valor médio por visita).",
            )
        with m3:
            st.metric(
                "Total faturado (histórico)",
                f"R$ {total_fat:,.2f}",
                help="Soma simulada dos serviços — em produção, vincule ao faturamento real e à margem de lucro.",
            )
        with m4:
            st.metric("Atendimentos", int(row_full.get("NumAtendimentos") or 0))

        alerta_txt = str(row_full.get("AlertaRetorno") or "").strip()
        if alerta_txt:
            st.warning(f"**Alerta de retorno:** {alerta_txt}")

        with st.expander("Anamnese (resumo clínico)", expanded=False):
            st.write(row_full.get("AnamneseResumo") or "_Sem registro._")

        st.markdown("##### Histórico de procedimentos (últimos serviços)")
        hist = st.session_state.paciente_historico.get(pid, [])
        if hist:
            df_hist = pd.DataFrame(hist)
            if "valor" in df_hist.columns:
                df_hist = df_hist.rename(
                    columns={
                        "data": "Data",
                        "servico": "Serviço",
                        "dentista": "Dentista",
                        "valor": "Valor (R$)",
                    }
                )
            st.dataframe(
                df_hist,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Valor (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                },
            )
        else:
            st.caption("Nenhum procedimento registrado no histórico.")

        st.markdown("##### Raio-X, documentos e contratos")
        st.caption(
            "Os arquivos ficam apenas na sessão deste navegador (demonstração). "
            "Em produção, envie para armazenamento seguro (S3, prontuário, etc.)."
        )
        u1, u2, u3 = st.columns(3)
        with u1:
            up_rx = st.file_uploader(
                "Imagens de raio-X",
                type=["png", "jpg", "jpeg", "webp", "pdf"],
                accept_multiple_files=True,
                key=f"up_rx_{pid}",
            )
            if st.button("Registrar raio-X", key=f"btn_rx_{pid}"):
                _registrar_uploads(pid, "raio_x", up_rx or [])
                st.rerun()
        with u2:
            up_doc = st.file_uploader(
                "Documentos do paciente",
                type=["pdf", "png", "jpg", "jpeg"],
                accept_multiple_files=True,
                key=f"up_doc_{pid}",
            )
            if st.button("Registrar documentos", key=f"btn_doc_{pid}"):
                _registrar_uploads(pid, "documentos", up_doc or [])
                st.rerun()
        with u3:
            up_ctr = st.file_uploader(
                "Documentos contratuais",
                type=["pdf", "doc", "docx"],
                accept_multiple_files=True,
                key=f"up_ctr_{pid}",
            )
            if st.button("Registrar contratos", key=f"btn_ctr_{pid}"):
                _registrar_uploads(pid, "contratuais", up_ctr or [])
                st.rerun()

        anexos = _garantir_anexos_paciente(pid)
        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            st.markdown("**Raio-X anexados**")
            for item in anexos.get("raio_x", []):
                st.caption(f"• {item['nome']} ({item['kb']} KB)")
            if not anexos.get("raio_x"):
                st.caption("_Nenhum._")
        with ac2:
            st.markdown("**Documentos do paciente**")
            for item in anexos.get("documentos", []):
                st.caption(f"• {item['nome']} ({item['kb']} KB)")
            if not anexos.get("documentos"):
                st.caption("_Nenhum._")
        with ac3:
            st.markdown("**Contratuais**")
            for item in anexos.get("contratuais", []):
                st.caption(f"• {item['nome']} ({item['kb']} KB)")
            if not anexos.get("contratuais"):
                st.caption("_Nenhum._")

        st.markdown("---")
        st.markdown("##### Editar cadastro")

        ult_d = _parse_data_br(str(row_full["Última Consulta"])) or date.today()
        proc_atual = row_full["Procedimento"]
        proc_idx = (
            list(PROCEDIMENTOS_PADRAO).index(proc_atual)
            if proc_atual in PROCEDIMENTOS_PADRAO
            else 0
        )
        dent_atual = row_full.get("Dentista", DENTISTAS_PADRAO[0])
        dent_idx = (
            list(DENTISTAS_PADRAO).index(dent_atual)
            if dent_atual in DENTISTAS_PADRAO
            else 0
        )
        pri_d = _parse_data_br(str(row_full.get("PrimeiroAtendimento") or "")) or ult_d

        with st.form("form_editar_paciente"):
            e_nome = st.text_input("Nome", value=str(row_full["Nome"]), key=f"ed_nome_{pid}")
            e_cpf = st.text_input("CPF", value=str(row_full["CPF"]), key=f"ed_cpf_{pid}")
            e_tel = st.text_input("Telefone", value=str(row_full["Telefone"]), key=f"ed_tel_{pid}")
            e_ult = st.date_input("Última consulta", value=ult_d, key=f"ed_ult_{pid}")
            e_proc = st.selectbox(
                "Último procedimento",
                PROCEDIMENTOS_PADRAO,
                index=proc_idx,
                key=f"ed_proc_{pid}",
            )
            e_dent = st.selectbox(
                "Dentista (último atendimento)",
                DENTISTAS_PADRAO,
                index=dent_idx,
                key=f"ed_dent_{pid}",
            )
            e_anam = st.text_area(
                "Anamnese (resumo)",
                value=str(row_full.get("AnamneseResumo") or ""),
                key=f"ed_anam_{pid}",
            )
            e_pri = st.date_input(
                "Primeiro atendimento",
                value=pri_d,
                key=f"ed_pri_{pid}",
            )
            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                e_saldo = st.number_input(
                    "Saldo devedor (R$)",
                    min_value=0.0,
                    value=float(row_full.get("SaldoDevedor") or 0.0),
                    step=50.0,
                    key=f"ed_saldo_{pid}",
                )
            with fc2:
                e_total = st.number_input(
                    "Total faturado (R$)",
                    min_value=0.0,
                    value=float(row_full.get("TotalFaturado") or 0.0),
                    step=100.0,
                    key=f"ed_total_{pid}",
                )
            with fc3:
                e_num = st.number_input(
                    "Nº de atendimentos",
                    min_value=0,
                    value=int(row_full.get("NumAtendimentos") or 0),
                    step=1,
                    key=f"ed_num_{pid}",
                )
            e_alerta = st.text_input(
                "Alerta de retorno",
                value=str(row_full.get("AlertaRetorno") or ""),
                key=f"ed_alerta_{pid}",
            )
            if st.form_submit_button("Salvar alterações", type="primary"):
                idx = st.session_state.pacientes_df["id"] == paciente_id
                st.session_state.pacientes_df.loc[idx, "Nome"] = e_nome.strip()
                st.session_state.pacientes_df.loc[idx, "CPF"] = (e_cpf or "").strip()
                st.session_state.pacientes_df.loc[idx, "Telefone"] = (e_tel or "").strip()
                st.session_state.pacientes_df.loc[idx, "Última Consulta"] = _fmt_data_br(e_ult)
                st.session_state.pacientes_df.loc[idx, "Procedimento"] = e_proc
                st.session_state.pacientes_df.loc[idx, "Dentista"] = e_dent
                st.session_state.pacientes_df.loc[idx, "AnamneseResumo"] = (e_anam or "").strip()
                st.session_state.pacientes_df.loc[idx, "PrimeiroAtendimento"] = _fmt_data_br(e_pri)
                st.session_state.pacientes_df.loc[idx, "SaldoDevedor"] = float(e_saldo)
                st.session_state.pacientes_df.loc[idx, "TotalFaturado"] = float(e_total)
                st.session_state.pacientes_df.loc[idx, "NumAtendimentos"] = int(e_num)
                st.session_state.pacientes_df.loc[idx, "AlertaRetorno"] = (e_alerta or "").strip()
                st.toast("Dados do paciente atualizados.", icon="✅")
                st.rerun()

elif guia == "Agendas":
    st.title("Agendas")
    consultas = st.session_state.agenda_consultas
    pac_df = st.session_state.pacientes_df

    ref = st.date_input(
        "Semana (escolha qualquer dia — exibimos seg–dom dessa semana)",
        value=date.today(),
        key="agenda_ref_semana",
    )
    seg = _segunda_da_semana(ref)
    dom = seg + timedelta(days=6)
    st.caption(
        f"**Semana:** {_fmt_data_br(seg)} a {_fmt_data_br(dom)}. "
        "Consultas em **ordem de horário**; horários livres permitem **nova consulta**. "
        "Ao **finalizar**, o valor é atualizado apenas nos campos financeiros do paciente na guia Pacientes e os indicadores de **hoje** na guia **Início** são atualizados."
    )

    st.markdown("##### Calendário semanal")
    cols_dia = st.columns(7)
    for i in range(7):
        d = seg + timedelta(days=i)
        with cols_dia[i]:
            st.markdown(f"**{DIAS_SEMANA_PT[i][:3]}**  \n`{d:%d/%m}`")
            lista = _consultas_dia_ordenadas(consultas, d)
            if not lista:
                st.caption("_Sem consultas._")
            for c in lista:
                nome = _paciente_nome_por_id(c["paciente_id"])
                emoji = {"agendada": "📌", "finalizada": "✅", "cancelada": "⛔"}.get(
                    c["status"], "•"
                )
                rot = f"{emoji} {c['hora']}\n{nome[:18]}{'…' if len(nome) > 18 else ''}"
                if st.button(rot, key=f"ag_pick_{c['id']}", use_container_width=True):
                    st.session_state.agenda_consulta_selecionada = c["id"]
                    st.rerun()

            ocupadas = {
                c["hora"]
                for c in lista
                if c["status"] in ("agendada", "finalizada")
            }
            livres = [h for h in HORARIOS_AGENDA if h not in ocupadas]
            with st.expander("+ Horário livre"):
                if not livres:
                    st.caption("Grade cheia (08:00–17:30, 30 min).")
                else:
                    iso_d = d.isoformat()
                    with st.form(f"form_nova_consulta_{iso_d}"):
                        h_sel = st.selectbox("Horário", livres, key=f"ag_h_{iso_d}")
                        pids = pac_df["id"].astype(int).tolist()
                        pid_new = st.selectbox(
                            "Paciente",
                            pids,
                            format_func=lambda x: _paciente_nome_por_id(int(x)),
                            key=f"ag_p_{iso_d}",
                        )
                        proc_new = st.selectbox(
                            "Procedimento", PROCEDIMENTOS_PADRAO, key=f"ag_pr_{iso_d}"
                        )
                        dent_new = st.selectbox(
                            "Dentista", DENTISTAS_PADRAO, key=f"ag_dn_{iso_d}"
                        )
                        val_new = st.number_input(
                            "Valor a cobrar (R$)",
                            min_value=0.0,
                            value=280.0,
                            step=50.0,
                            key=f"ag_vl_{iso_d}",
                        )
                        if st.form_submit_button("Agendar consulta"):
                            if _consulta_ocupando_slot(st.session_state.agenda_consultas, d, h_sel):
                                st.error("Este horário acabou de ser preenchido. Atualize e tente outro.")
                            else:
                                cid = int(st.session_state.agenda_next_id)
                                st.session_state.agenda_consultas.append(
                                    {
                                        "id": cid,
                                        "data": d,
                                        "hora": h_sel,
                                        "paciente_id": int(pid_new),
                                        "procedimento": proc_new,
                                        "dentista": dent_new,
                                        "valor": float(val_new),
                                        "status": "agendada",
                                    }
                                )
                                st.session_state.agenda_next_id = cid + 1
                                st.toast("Consulta agendada.", icon="📅")
                                st.rerun()

    st.markdown("---")
    st.markdown("##### Detalhe da consulta")
    sel_id = st.session_state.agenda_consulta_selecionada
    if sel_id is None:
        st.info("Clique no **nome/horário** de uma consulta na grade acima para ver procedimento, valores e vínculo financeiro do paciente.")
    else:
        csel = next((x for x in consultas if x["id"] == sel_id), None)
        if csel is None:
            st.session_state.agenda_consulta_selecionada = None
            st.warning("Consulta não encontrada.")
            st.rerun()
        else:
            pid = int(csel["paciente_id"])
            nome_p = _paciente_nome_por_id(pid)

            st.subheader(f"{nome_p}")
            st.write(
                f"**Data e horário:** {_fmt_data_br(csel['data'])} às **{csel['hora']}**  \n"
                f"**Procedimento:** {csel['procedimento']}  \n"
                f"**Dentista:** {csel['dentista']}  \n"
                f"**Valor previsto / cobrado (esta consulta):** R$ {float(csel['valor']):,.2f}  \n"
                f"**Status:** **{csel['status']}**"
            )

            st.caption(
                "Ao finalizar esta consulta, o valor é atualizado apenas nos campos financeiros do paciente na guia Pacientes. "
                "A guia Agendas não mostra saldo devedor, total faturado, ticket médio ou número de atendimentos."
            )

            b1, b2, b3 = st.columns(3)
            with b1:
                if csel["status"] == "agendada":
                    if st.button("Consulta finalizada", type="primary", key="ag_fin"):
                        _agenda_aplicar_finalizada(int(sel_id))
                        st.toast("Consulta finalizada e financeiro do paciente atualizado.", icon="✅")
                        st.rerun()
                else:
                    st.caption("—")
            with b2:
                if csel["status"] == "agendada":
                    if st.button("Consulta cancelada", key="ag_canc"):
                        _agenda_aplicar_cancelada(int(sel_id))
                        st.toast("Consulta cancelada.", icon="⛔")
                        st.rerun()
                else:
                    st.caption("—")
            with b3:
                if st.button("Fechar painel", key="ag_close"):
                    st.session_state.agenda_consulta_selecionada = None
                    st.rerun()

            if csel["status"] == "finalizada":
                st.success("Esta consulta já foi finalizada; alterações financeiras já foram aplicadas.")
            elif csel["status"] == "cancelada":
                st.warning("Consulta cancelada — não altera totais do paciente.")
