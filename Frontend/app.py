"""
Dashboard clínica odontológica — Streamlit + Plotly (Ciclo 2).

Mesma interface do Ciclo 1, agora consumindo o backend FastAPI (via api_client
e dados.py). Os dados são persistidos no PostgreSQL — não somem ao recarregar.
Execute (com o backend no ar): streamlit run app.py
"""
from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dados

# -----------------------------------------------------------------------------
# Configuração da página
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Clínica Odontológica",
    page_icon="🦷",
    layout="wide",
    initial_sidebar_state="expanded",
)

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

PROCEDIMENTOS_PADRAO = (
    "Limpeza", "Restauração", "Avaliação", "Canal", "Extração", "Clareamento", "Prótese",
)


# -----------------------------------------------------------------------------
# Utilidades de data/hora (iguais ao Ciclo 1)
# -----------------------------------------------------------------------------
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


# -----------------------------------------------------------------------------
# Gráficos (idênticos ao Ciclo 1)
# -----------------------------------------------------------------------------
def fig_linha_mes(df_mes: pd.DataFrame, total_mes: int) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df_mes["dia"], y=df_mes["realizadas"], mode="lines+markers",
            name="Realizadas", line=dict(color="#0d9488", width=2.5),
            marker=dict(size=7, color="#0f766e"), fill="tozeroy",
            fillcolor="rgba(20, 184, 166, 0.12)",
        )
    )
    fig.update_layout(
        title=dict(text=f"Consultas realizadas por dia no mês <span style='font-size:13px;color:#64748b'>(total no mês: {total_mes})</span>", font=dict(size=15)),
        height=320, margin=dict(l=40, r=24, t=56, b=40),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(248,250,252,0.9)",
        xaxis_title="Dia", yaxis_title="Quantidade", showlegend=False, hovermode="x unified",
    )
    fig.update_xaxes(dtick=1, gridcolor="#e2e8f0")
    fig.update_yaxes(gridcolor="#e2e8f0", rangemode="tozero", dtick=1)
    return fig


def fig_barras_dia(realizadas: int, faltas: int) -> go.Figure:
    fig = go.Figure(data=[go.Bar(
        x=["Realizadas", "Faltas"], y=[realizadas, faltas],
        marker_color=["#14b8a6", "#f97316"], text=[str(realizadas), str(faltas)],
        textposition="outside",
    )])
    fig.update_layout(
        title="Hoje: realizadas × faltas", height=280, margin=dict(l=40, r=24, t=48, b=40),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(248,250,252,0.9)",
        yaxis_title="Quantidade", showlegend=False,
    )
    fig.update_yaxes(gridcolor="#e2e8f0", rangemode="tozero", dtick=1)
    return fig


# -----------------------------------------------------------------------------
# Cache de dados vindos da API (recarregado quando algo muda)
# -----------------------------------------------------------------------------
def _carregar_tudo():
    st.session_state.pacientes_df = dados.carregar_pacientes_df()
    st.session_state.agenda_consultas = dados.carregar_consultas()


def init_estado():
    if "usuario" not in st.session_state:
        st.session_state.usuario = None
    if "pacientes_df" not in st.session_state or "agenda_consultas" not in st.session_state:
        try:
            _carregar_tudo()
        except Exception as e:
            st.session_state.pacientes_df = pd.DataFrame()
            st.session_state.agenda_consultas = []
            st.session_state._erro_api = str(e)
    if "pacientes_mostrar_novo" not in st.session_state:
        st.session_state.pacientes_mostrar_novo = False
    if "agenda_consulta_selecionada" not in st.session_state:
        st.session_state.agenda_consulta_selecionada = None


# -----------------------------------------------------------------------------
# Helpers de leitura (sobre o cache em memória)
# -----------------------------------------------------------------------------
def _paciente_nome_por_id(pid: int) -> str:
    df = st.session_state.pacientes_df
    hit = df.loc[df["id"] == int(pid)]
    if len(hit):
        return str(hit.iloc[0]["Nome"])
    return f"Paciente #{pid}"


def _ticket_medio_row(r: pd.Series) -> float:
    n = int(r.get("NumAtendimentos") or 0)
    if n <= 0:
        return 0.0
    return float(r.get("TotalFaturado") or 0.0) / n


def _ordenar_por_ultima_consulta(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["_dt"] = out["Última Consulta"].map(_parse_data_br)
    out = out.sort_values("_dt", ascending=False, na_position="last").drop(columns=["_dt"])
    return out.reset_index(drop=True)


def _pacientes_df_exibicao(view: pd.DataFrame) -> pd.DataFrame:
    v = view.copy()
    v["Ticket médio"] = v.apply(_ticket_medio_row, axis=1)
    cols_map = {
        "Nome": "Nome", "CPF": "CPF", "Telefone": "Telefone",
        "Última Consulta": "Última consulta", "Procedimento": "Último procedimento",
        "Dentista": "Dentista (último)", "SaldoDevedor": "Saldo devedor (R$)",
        "Ticket médio": "Ticket médio (R$)", "TotalFaturado": "Total faturado (R$)",
        "AlertaRetorno": "Alerta de retorno",
    }
    return v[[c for c in cols_map if c in v.columns]].rename(columns=cols_map)


def _consultas_dia_ordenadas(consultas, dia):
    do_dia = [c for c in consultas if c["data"] == dia]
    do_dia.sort(key=lambda x: _parse_hora(x["hora"]))
    return do_dia


def _consulta_ocupando_slot(consultas, dia, hora):
    for c in consultas:
        if c["data"] == dia and c["hora"] == hora and c["status"] in ("agendada", "finalizada"):
            return c
    return None


def stats_agenda_para_dashboard(d, consultas):
    do_dia = [c for c in consultas if c["data"] == d]
    return {
        "marcadas": sum(1 for c in do_dia if c["status"] in ("agendada", "finalizada", "cancelada")),
        "realizadas": sum(1 for c in do_dia if c["status"] == "finalizada"),
        "pendentes": sum(1 for c in do_dia if c["status"] == "agendada"),
        "faltas": sum(1 for c in do_dia if c["status"] == "cancelada"),
    }


def df_mes_realizadas_de_agenda(year, month, consultas):
    _, ultimo = calendar.monthrange(year, month)
    rows = []
    for dia in range(1, ultimo + 1):
        d = date(year, month, dia)
        n = sum(1 for c in consultas if c["data"] == d and c["status"] == "finalizada")
        rows.append({"dia": dia, "data": d, "realizadas": n})
    return pd.DataFrame(rows)


def _consultas_dia_agenda(dia, consultas):
    linhas = []
    for c in _consultas_dia_ordenadas(consultas, dia):
        if c["status"] != "agendada":
            continue
        linhas.append({
            "Data": _fmt_data_br(c["data"]), "Horário": c["hora"],
            "Paciente": _paciente_nome_por_id(int(c["paciente_id"])),
            "Procedimento": c["procedimento"],
        })
    return pd.DataFrame(linhas)


# =============================================================================
# Login
# =============================================================================
init_estado()

if st.session_state.usuario is None:
    st.markdown("## 🦷 Clínica Odontológica")
    st.caption("Acesso restrito aos funcionários (REQ02).")
    if st.session_state.get("_erro_api"):
        st.error(f"Não consegui falar com o backend: {st.session_state._erro_api}")
        st.info("Verifique se o backend está no ar (docker compose up).")
    with st.form("login"):
        email = st.text_input("E-mail", value="recepcao@nobuyuki.com")
        senha = st.text_input("Senha", type="password", value="1234")
        if st.form_submit_button("Entrar", type="primary"):
            try:
                st.session_state.usuario = dados.api.login(email, senha)
                _carregar_tudo()
                st.rerun()
            except Exception as e:
                st.error(str(e))
    st.stop()

# =============================================================================
# Sidebar
# =============================================================================
u = st.session_state.usuario
st.sidebar.markdown("### 🦷 Clínica")
st.sidebar.caption(f"{u['nome']} — {u['papel']}")
guia = st.sidebar.radio(" ", ("Início", "Pacientes", "Agendas"), label_visibility="collapsed")
if st.sidebar.button("Recarregar dados"):
    _carregar_tudo()
    st.rerun()
if st.sidebar.button("Sair"):
    st.session_state.usuario = None
    st.rerun()

# =============================================================================
# Início
# =============================================================================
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
            inicio = st.date_input("De", value=hoje.replace(day=1), label_visibility="collapsed", format="DD/MM/YYYY")
        with c2:
            fim = st.date_input("Até", value=hoje, label_visibility="collapsed", format="DD/MM/YYYY")

    if inicio > fim:
        st.error("A data inicial não pode ser posterior à final.")
        st.stop()

    consultas_ag = st.session_state.agenda_consultas
    agendadas_hoje = sum(1 for c in consultas_ag if c["data"] == hoje and c["status"] == "agendada")
    if agendadas_hoje > 0:
        st.warning(f"**{agendadas_hoje}** consulta(s) agendada(s) para hoje na agenda. Verifique a agenda e entre em contato.")

    stats = stats_agenda_para_dashboard(hoje, consultas_ag)
    marcadas, realizadas = stats["marcadas"], stats["realizadas"]
    pendentes, faltas = stats["pendentes"], stats["faltas"]
    pct = (realizadas / marcadas * 100) if marcadas else 0.0

    st.caption(
        "Indicadores de **hoje** refletem a **Agenda** (marcadas = agendadas + finalizadas + canceladas; "
        "pendentes = ainda agendadas; realizadas = finalizadas; canceladas contam como «faltas/cancelamentos» no gráfico)."
    )
    m1, m2, m3 = st.columns(3)
    m1.metric("Consultas marcadas (hoje)", marcadas)
    m2.metric("Consultas realizadas", realizadas)
    m3.metric("Consultas pendentes", pendentes)

    df_consultas_hoje = pd.DataFrame([
        {"Indicador": "Consultas marcadas (hoje)", "Quantidade": int(marcadas)},
        {"Indicador": "Consultas realizadas (hoje)", "Quantidade": int(realizadas)},
        {"Indicador": "Consultas pendentes (hoje)", "Quantidade": int(pendentes)},
        {"Indicador": "Consultas canceladas (hoje)", "Quantidade": int(faltas)},
    ])
    st.table(df_consultas_hoje)

    st.markdown("**Conclusão do dia**")
    st.progress(min(pct / 100.0, 1.0))
    st.caption(
        f"{pct:.0f}% das consultas previstas para hoje já foram **finalizadas**."
        if marcadas else "Nenhuma consulta registrada na agenda para hoje."
    )

    st.markdown("---")
    df_mes = df_mes_realizadas_de_agenda(fim.year, fim.month, consultas_ag)
    total_mes = int(df_mes["realizadas"].sum())
    g1, g2 = st.columns(2)
    with g1:
        st.plotly_chart(fig_linha_mes(df_mes, total_mes), use_container_width=True)
    with g2:
        st.plotly_chart(fig_barras_dia(realizadas, faltas), use_container_width=True)

    st.markdown("### Consultas do dia seguinte")
    n_linhas = st.slider("Quantidade de linhas na tabela", 3, 5, 5, key="n_consultas")
    df_prox = _consultas_dia_agenda(hoje + timedelta(days=1), consultas_ag).head(n_linhas)
    if df_prox.empty:
        st.caption("Nenhuma consulta agendada para o dia seguinte na agenda.")
    else:
        st.dataframe(df_prox, use_container_width=True, hide_index=True)

    st.caption(f"Filtro de período (dia/mês/ano): {inicio:%d/%m/%Y} — {fim:%d/%m/%Y}.")

# =============================================================================
# Pacientes
# =============================================================================
elif guia == "Pacientes":
    st.title("Pacientes")
    st.caption("Dados persistidos no banco (PostgreSQL) — sobrevivem ao recarregar a página.")

    df = st.session_state.pacientes_df.copy()
    row_busca, row_btn = st.columns([3, 1])
    with row_busca:
        busca = st.text_input("Buscar por nome", placeholder="Digite parte do nome…", key="pac_busca_nome")
    with row_btn:
        st.caption(" ")
        if st.button("Novo cadastro", type="primary", use_container_width=True):
            st.session_state.pacientes_mostrar_novo = True

    q = (busca or "").strip().lower()
    if q and not df.empty:
        view = df.loc[df["Nome"].str.lower().str.contains(q, na=False)].copy()
    else:
        view = df.copy()
    if not view.empty:
        view = _ordenar_por_ultima_consulta(view)

    if st.session_state.pacientes_mostrar_novo:
        st.markdown("##### Novo paciente")
        with st.form("form_novo_paciente"):
            n_nome = st.text_input("Nome *")
            n_cpf = st.text_input("CPF (11 dígitos, somente números) *")
            n_tel = st.text_input("Telefone")
            n_ult = st.date_input("Última consulta", value=date.today(), format="DD/MM/YYYY")
            n_proc = st.selectbox("Último procedimento", PROCEDIMENTOS_PADRAO)
            dentistas_lst = [d["nome"] for d in dados.dentistas()]
            n_dent = st.selectbox("Dentista (último atendimento)", dentistas_lst or ["—"])
            n_anam = st.text_area("Anamnese (resumo: alergias, condições, medicamentos) *")
            n_pri = st.date_input("Data do primeiro atendimento", value=n_ult, format="DD/MM/YYYY")
            c1, c2, c3 = st.columns(3)
            n_saldo = c1.number_input("Saldo devedor (R$)", min_value=0.0, value=0.0, step=50.0)
            n_total = c2.number_input("Total faturado (R$)", min_value=0.0, value=0.0, step=100.0)
            n_num = c3.number_input("Nº de atendimentos", min_value=0, value=1, step=1)
            n_alerta = st.text_input("Alerta de retorno")
            cs, cc = st.columns(2)
            salvar = cs.form_submit_button("Salvar cadastro", type="primary")
            cancelar = cc.form_submit_button("Cancelar")

        if salvar:
            if not (n_nome or "").strip() or not (n_anam or "").strip():
                st.error("Nome e anamnese são obrigatórios.")
            else:
                try:
                    dados.criar_paciente({
                        "Nome": n_nome.strip(), "CPF": (n_cpf or "").strip(),
                        "Telefone": (n_tel or "").strip(), "AnamneseResumo": n_anam.strip(),
                        "Última Consulta": _fmt_data_br(n_ult), "Procedimento": n_proc,
                        "Dentista": n_dent, "PrimeiroAtendimento": _fmt_data_br(n_pri),
                        "SaldoDevedor": float(n_saldo), "TotalFaturado": float(n_total),
                        "NumAtendimentos": int(n_num), "AlertaRetorno": (n_alerta or "").strip(),
                    })
                    st.session_state.pacientes_mostrar_novo = False
                    _carregar_tudo()
                    st.toast("Paciente cadastrado.", icon="✅")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
        if cancelar:
            st.session_state.pacientes_mostrar_novo = False
            st.rerun()

    st.markdown("##### Lista de pacientes")
    st.caption("Ordenado pela **última consulta** (mais recente primeiro).")
    if view.empty:
        st.info("Nenhum paciente encontrado.")
    else:
        st.dataframe(
            _pacientes_df_exibicao(view), use_container_width=True, hide_index=True,
            column_config={
                "Saldo devedor (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                "Ticket médio (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                "Total faturado (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
            },
        )

    if not view.empty:
        st.markdown("---")
        st.markdown("##### Editar informações")
        ids = view["id"].astype(int).tolist()
        if st.session_state.get("pac_edit_select") not in ids:
            st.session_state.pac_edit_select = ids[0]

        def _label_pid(pid):
            row = view.loc[view["id"] == pid].iloc[0]
            return f"{row['Nome']} — CPF {row['CPF']}"

        paciente_id = st.selectbox("Selecione o paciente", options=ids, format_func=_label_pid, key="pac_edit_select")
        row_full = st.session_state.pacientes_df.loc[st.session_state.pacientes_df["id"] == paciente_id].iloc[0]
        pid = int(paciente_id)

        ticket = _ticket_medio_row(row_full)
        total_fat = float(row_full.get("TotalFaturado") or 0.0)
        saldo = float(row_full.get("SaldoDevedor") or 0.0)

        st.markdown(f"### Ficha: **{row_full['Nome']}**")
        e1, e2, e3, e4 = st.columns(4)
        e1.metric("Saldo devedor", f"R$ {saldo:,.2f}")
        e2.metric("Ticket médio", f"R$ {ticket:,.2f}")
        e3.metric("Total faturado", f"R$ {total_fat:,.2f}")
        e4.metric("Atendimentos", int(row_full.get("NumAtendimentos") or 0))

        alerta_txt = str(row_full.get("AlertaRetorno") or "").strip()
        if alerta_txt:
            st.warning(f"**Alerta de retorno:** {alerta_txt}")

        with st.expander("Anamnese (resumo clínico)"):
            st.write(row_full.get("AnamneseResumo") or "_Sem registro._")

        st.markdown("##### Histórico de procedimentos")
        hist = dados.historico_de(pid)
        if hist:
            df_hist = pd.DataFrame(hist).rename(columns={
                "data": "Data", "servico": "Serviço", "dentista": "Dentista", "valor": "Valor (R$)",
            })
            st.dataframe(df_hist, use_container_width=True, hide_index=True,
                         column_config={"Valor (R$)": st.column_config.NumberColumn(format="R$ %.2f")})
        else:
            st.caption("Nenhum procedimento registrado.")

        st.markdown("##### Raio-X, documentos e contratos")
        anexos = dados.anexos_de(pid)
        u1, u2, u3 = st.columns(3)
        with u1:
            up_rx = st.file_uploader("Imagens de raio-X", type=["png", "jpg", "jpeg", "webp", "pdf"],
                                     accept_multiple_files=True, key=f"up_rx_{pid}")
            if st.button("Registrar raio-X", key=f"btn_rx_{pid}"):
                for f in (up_rx or []):
                    dados.registrar_anexo(pid, "raio_x", f.name, round(len(f.getvalue()) / 1024, 1))
                st.rerun()
        with u2:
            up_doc = st.file_uploader("Documentos do paciente", type=["pdf", "png", "jpg", "jpeg"],
                                      accept_multiple_files=True, key=f"up_doc_{pid}")
            if st.button("Registrar documentos", key=f"btn_doc_{pid}"):
                for f in (up_doc or []):
                    dados.registrar_anexo(pid, "documentos", f.name, round(len(f.getvalue()) / 1024, 1))
                st.rerun()
        with u3:
            up_ctr = st.file_uploader("Documentos contratuais", type=["pdf", "doc", "docx"],
                                      accept_multiple_files=True, key=f"up_ctr_{pid}")
            if st.button("Registrar contratos", key=f"btn_ctr_{pid}"):
                for f in (up_ctr or []):
                    dados.registrar_anexo(pid, "contratuais", f.name, round(len(f.getvalue()) / 1024, 1))
                st.rerun()

        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            st.markdown("**Raio-X anexados**")
            for it in anexos.get("raio_x", []):
                st.caption(f"• {it['nome']} ({it['kb']} KB)")
            if not anexos.get("raio_x"):
                st.caption("_Nenhum._")
        with ac2:
            st.markdown("**Documentos do paciente**")
            for it in anexos.get("documentos", []):
                st.caption(f"• {it['nome']} ({it['kb']} KB)")
            if not anexos.get("documentos"):
                st.caption("_Nenhum._")
        with ac3:
            st.markdown("**Contratuais**")
            for it in anexos.get("contratuais", []):
                st.caption(f"• {it['nome']} ({it['kb']} KB)")
            if not anexos.get("contratuais"):
                st.caption("_Nenhum._")

        st.markdown("---")
        st.markdown("##### Editar cadastro")
        ult_d = _parse_data_br(str(row_full["Última Consulta"])) or date.today()
        pri_d = _parse_data_br(str(row_full.get("PrimeiroAtendimento") or "")) or ult_d
        proc_atual = row_full["Procedimento"] if row_full["Procedimento"] in PROCEDIMENTOS_PADRAO else PROCEDIMENTOS_PADRAO[0]
        dentistas_lst = [d["nome"] for d in dados.dentistas()]
        dent_atual = row_full.get("Dentista")
        dent_idx = dentistas_lst.index(dent_atual) if dent_atual in dentistas_lst else 0

        with st.form("form_editar_paciente"):
            e_nome = st.text_input("Nome", value=str(row_full["Nome"]), key=f"ed_nome_{pid}")
            e_cpf = st.text_input("CPF", value=str(row_full["CPF"]), key=f"ed_cpf_{pid}")
            e_tel = st.text_input("Telefone", value=str(row_full["Telefone"] or ""), key=f"ed_tel_{pid}")
            e_ult = st.date_input("Última consulta", value=ult_d, key=f"ed_ult_{pid}", format="DD/MM/YYYY")
            e_proc = st.selectbox("Último procedimento", PROCEDIMENTOS_PADRAO,
                                  index=PROCEDIMENTOS_PADRAO.index(proc_atual), key=f"ed_proc_{pid}")
            e_dent = st.selectbox("Dentista (último)", dentistas_lst or ["—"], index=dent_idx, key=f"ed_dent_{pid}")
            e_anam = st.text_area("Anamnese (resumo)", value=str(row_full.get("AnamneseResumo") or ""), key=f"ed_anam_{pid}")
            e_pri = st.date_input("Primeiro atendimento", value=pri_d, key=f"ed_pri_{pid}", format="DD/MM/YYYY")
            f1, f2, f3 = st.columns(3)
            e_saldo = f1.number_input("Saldo devedor (R$)", min_value=0.0, value=saldo, step=50.0, key=f"ed_saldo_{pid}")
            e_total = f2.number_input("Total faturado (R$)", min_value=0.0, value=total_fat, step=100.0, key=f"ed_total_{pid}")
            e_num = f3.number_input("Nº de atendimentos", min_value=0, value=int(row_full.get("NumAtendimentos") or 0), step=1, key=f"ed_num_{pid}")
            e_alerta = st.text_input("Alerta de retorno", value=str(row_full.get("AlertaRetorno") or ""), key=f"ed_alerta_{pid}")
            if st.form_submit_button("Salvar alterações", type="primary"):
                try:
                    dados.editar_paciente(pid, {
                        "Nome": e_nome.strip(), "CPF": (e_cpf or "").strip(),
                        "Telefone": (e_tel or "").strip(), "Última Consulta": _fmt_data_br(e_ult),
                        "Procedimento": e_proc, "Dentista": e_dent, "AnamneseResumo": (e_anam or "").strip(),
                        "PrimeiroAtendimento": _fmt_data_br(e_pri), "SaldoDevedor": float(e_saldo),
                        "TotalFaturado": float(e_total), "NumAtendimentos": int(e_num),
                        "AlertaRetorno": (e_alerta or "").strip(),
                    })
                    _carregar_tudo()
                    st.toast("Dados atualizados.", icon="✅")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

# =============================================================================
# Agendas
# =============================================================================
elif guia == "Agendas":
    st.title("Agendas")
    consultas = st.session_state.agenda_consultas

    ref = st.date_input("Semana (escolha qualquer dia)", value=date.today(), key="agenda_ref_semana", format="DD/MM/YYYY")
    seg = _segunda_da_semana(ref)
    dom = seg + timedelta(days=6)
    st.caption(
        f"**Semana:** {_fmt_data_br(seg)} a {_fmt_data_br(dom)}. "
        "Consultas em **ordem de horário**; horários livres permitem **nova consulta**. "
        "Ao **finalizar**, o financeiro do paciente é atualizado no banco."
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
                emoji = {"agendada": "📌", "finalizada": "✅", "cancelada": "⛔"}.get(c["status"], "•")
                rot = f"{emoji} {c['hora']}\n{nome[:18]}{'…' if len(nome) > 18 else ''}"
                if st.button(rot, key=f"ag_pick_{c['id']}", use_container_width=True):
                    st.session_state.agenda_consulta_selecionada = c["id"]
                    st.rerun()

            ocupadas = {c["hora"] for c in lista if c["status"] in ("agendada", "finalizada")}
            livres = [h for h in HORARIOS_AGENDA if h not in ocupadas]
            with st.expander("+ Horário livre"):
                if not livres:
                    st.caption("Grade cheia (08:00–17:30).")
                else:
                    iso_d = d.isoformat()
                    with st.form(f"form_nova_consulta_{iso_d}"):
                        h_sel = st.selectbox("Horário", livres, key=f"ag_h_{iso_d}")
                        pdf = st.session_state.pacientes_df
                        pids = pdf["id"].astype(int).tolist() if not pdf.empty else []
                        pid_new = st.selectbox("Paciente", pids, format_func=lambda x: _paciente_nome_por_id(int(x)), key=f"ag_p_{iso_d}")
                        proc_new = st.selectbox("Procedimento", PROCEDIMENTOS_PADRAO, key=f"ag_pr_{iso_d}")
                        dentistas_lst = dados.dentistas()
                        dent_new = st.selectbox("Dentista", [d2["nome"] for d2 in dentistas_lst], key=f"ag_dn_{iso_d}")
                        val_new = st.number_input("Valor a cobrar (R$)", min_value=1.0, value=280.0, step=50.0, key=f"ag_vl_{iso_d}")
                        if st.form_submit_button("Agendar consulta"):
                            try:
                                func_id = dados.func_id_por_nome(dent_new)
                                dados.agendar_consulta(d, h_sel, int(pid_new), int(func_id), proc_new, dent_new, float(val_new))
                                _carregar_tudo()
                                st.toast("Consulta agendada.", icon="📅")
                                st.rerun()
                            except Exception as e:
                                st.error(str(e))

    st.markdown("---")
    st.markdown("##### Detalhe da consulta")
    sel_id = st.session_state.agenda_consulta_selecionada
    if sel_id is None:
        st.info("Clique no **nome/horário** de uma consulta na grade acima.")
    else:
        csel = next((x for x in consultas if x["id"] == sel_id), None)
        if csel is None:
            st.session_state.agenda_consulta_selecionada = None
            st.warning("Consulta não encontrada.")
            st.rerun()
        else:
            nome_p = _paciente_nome_por_id(int(csel["paciente_id"]))
            st.subheader(nome_p)
            st.write(
                f"**Data e horário:** {_fmt_data_br(csel['data'])} às **{csel['hora']}**  \n"
                f"**Procedimento:** {csel['procedimento']}  \n"
                f"**Dentista:** {csel['dentista']}  \n"
                f"**Valor:** R$ {float(csel['valor']):,.2f}  \n"
                f"**Status:** **{csel['status']}**"
            )
            b1, b2, b3 = st.columns(3)
            with b1:
                if csel["status"] == "agendada" and st.button("Consulta finalizada", type="primary", key="ag_fin"):
                    dados.finalizar_consulta(int(sel_id))
                    _carregar_tudo()
                    st.toast("Consulta finalizada e financeiro atualizado.", icon="✅")
                    st.rerun()
            with b2:
                if csel["status"] == "agendada" and st.button("Consulta cancelada", key="ag_canc"):
                    dados.cancelar_consulta(int(sel_id))
                    _carregar_tudo()
                    st.toast("Consulta cancelada.", icon="⛔")
                    st.rerun()
            with b3:
                if st.button("Fechar painel", key="ag_close"):
                    st.session_state.agenda_consulta_selecionada = None
                    st.rerun()

            if csel["status"] == "finalizada":
                st.success("Consulta já finalizada; alterações financeiras aplicadas.")
            elif csel["status"] == "cancelada":
                st.warning("Consulta cancelada — não altera totais do paciente.")
