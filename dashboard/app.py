#!/usr/bin/env python3
"""
ATTITUDE TRANSPORTES – Dashboard Last Mile
Menu: Monitoramento | PNR
Visual inspirado no portal Mercado Livre (fundo claro, cards limpos)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from io import BytesIO


import json as _json

USER_FILE = Path(__file__).parent.parent / "data" / "user_session.json"

def save_user_session(nome, cargo, base):
    """Salva dados do usuário em arquivo."""
    USER_FILE.parent.mkdir(parents=True, exist_ok=True)
    USER_FILE.write_text(_json.dumps({"nome": nome, "cargo": cargo, "base": base}), encoding="utf-8")

def load_user_session():
    """Carrega dados do usuário do arquivo."""
    if USER_FILE.exists():
        try:
            return _json.loads(USER_FILE.read_text(encoding="utf-8"))
        except:
            return None
    return None


import streamlit as st
from streamlit_option_menu import option_menu
from streamlit_extras.metric_cards import style_metric_cards
import numpy as np
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="ATTITUDE TRANSPORTES",
    page_icon="🚛",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Tema claro premium
ORANGE = "#FF6B00"
BG = "#F5F5F5"
CARD = "#FFFFFF"
TEXT = "#1A1A1A"
MUTED = "#6B7280"
BORDER = "#E5E7EB"

st.markdown("""
<style>

.att-header { background: linear-gradient(135deg, #1E3A5F 0%, #2D4A6F 100%); padding: 16px 24px; border-radius: 0 0 16px 16px; margin-bottom: 16px; }
.att-header__logo { display: flex; align-items: center; gap: 12px; }
.att-header__mark { width: 32px; height: 32px; background: #F97316; border-radius: 8px; }
.att-header__title { font-weight: 700; font-size: 1.2rem; color: white; letter-spacing: 0.5px; }

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
    --brand-orange: #FF6B00;
    --brand-orange-dark: #E05A00;
    --bg-canvas: #F6F7F9;
    --bg-surface: #FFFFFF;
    --text-primary: #111827;
    --text-secondary: #6B7280;
    --border-subtle: #E5E7EB;
    --radius-lg: 12px;
    --shadow-sm: 0 1px 2px rgba(17, 24, 39, 0.04);
    --shadow-md: 0 4px 12px rgba(17, 24, 39, 0.08);
}

html, body, [class*="css"], .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    background-color: var(--bg-canvas);
    color: var(--text-primary);
}

[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 12px !important; max-width: 1440px; }
header[data-testid="stHeader"] { display: none !important; height: 0 !important; }
#MainMenu, footer { visibility: hidden; }

[data-testid="stMetric"] {
    background-color: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-top: 3px solid var(--brand-orange);
    border-radius: var(--radius-lg);
    padding: 1rem 1.2rem;
    box-shadow: var(--shadow-sm);
}
[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    box-shadow: var(--shadow-md);
}
[data-testid="stMetricLabel"] p {
    color: var(--text-secondary) !important;
    font-size: 0.74rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
[data-testid="stMetricValue"] {
    color: var(--text-primary) !important;
    font-size: 1.85rem !important;
    font-weight: 700 !important;
}

.stButton > button {
    background-color: var(--brand-orange);
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    font-weight: 600;
}
.stButton > button:hover {
    background-color: var(--brand-orange-dark);
    color: #FFFFFF;
}

[data-testid="stDataFrame"] {
    background-color: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-lg);
}

.section { font-size: 1.05rem; font-weight: 600; margin: 20px 0 10px 0; color: var(--text-primary); }

.kpi-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-top: 3px solid var(--brand-orange);
    border-radius: var(--radius-lg);
    padding: 1rem 1.2rem;
    box-shadow: var(--shadow-sm);
    text-align: center;
    transition: transform 0.2s, box-shadow 0.2s;
}
.kpi-card:hover {
    transform: translateY(-2px);
    box-shadow: var(--shadow-md);
}
.kpi-value { font-size: 1.85rem; font-weight: 700; color: var(--text-primary); }
.kpi-label { font-size: 0.74rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600; }

[data-testid="stHorizontalBlock"] { gap: 16px !important; align-items: flex-end !important; }
[data-testid="stDataFrame"] { margin-top: 16px; margin-bottom: 32px; }

@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.6; } }
</style>
""", unsafe_allow_html=True)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LATEST_FILE = DATA_DIR / "routes_latest.json"


def load_latest_data() -> dict | None:
    if LATEST_FILE.exists():
        with open(LATEST_FILE, encoding="utf-8") as f:
            return json.load(f)
    timed = sorted(DATA_DIR.glob("routes_2*.json"), reverse=True) if DATA_DIR.exists() else []
    if timed:
        with open(timed[0], encoding="utf-8") as f:
            return json.load(f)
    return None


def format_orh(minutes) -> str:
    if minutes is None or (isinstance(minutes, float) and pd.isna(minutes)):
        return "—"
    try:
        m = int(float(minutes))
        if m <= 0:
            return "0min"
        h, rem = divmod(m, 60)
        return f"{h}h {rem:02d}min" if h > 0 else f"{rem}min"
    except (ValueError, TypeError):
        return str(minutes)


def routes_to_df(routes: list[dict]) -> pd.DataFrame:
    rows = []
    for r in routes:
        driver = r.get("driver") or {}
        vehicle = r.get("vehicle") or {}
        counters = r.get("counters") or {}
        shipment = r.get("shipment") or {}
        timing = r.get("timing") or {}
        if not isinstance(driver, dict):
            driver = {"name": str(driver)}
        if not isinstance(vehicle, dict):
            vehicle = {"license": str(vehicle)}
        rows.append({
            "ID": r.get("id"),
            "Cluster": r.get("cluster"),
            "Status": r.get("status"),
            "Base": r.get("facility_id") or r.get("facility") or r.get("service_center_id"),
            "Ciclo": r.get("cycle_name") or r.get("cycle"),
            "Motorista": driver.get("name") if isinstance(driver, dict) else driver,
            "Placa": vehicle.get("license") if isinstance(vehicle, dict) else vehicle,
            "Pendentes": counters.get("pending", 0) if counters else r.get("pending", 0),
            "Entregues": counters.get("delivered", 0) if counters else r.get("delivered", 0),
            "Total": counters.get("total", 0) if counters else r.get("total", 0),
            "Insucessos": (shipment.get("failed_deliveries") or shipment.get("failedDeliveries") or counters.get("failed") or r.get("failed") or 0),
            "ORH": timing.get("orh") if timing else r.get("orh"),
            "ORH_fmt": format_orh(timing.get("orh") if timing else r.get("orh")),
        })
    return pd.DataFrame(rows)


def page_monitoramento():
    data = load_latest_data()
    if not data:
        st.info("Nenhum dado de monitoramento encontrado. Rode o coletor primeiro.")
        return

    routes = data.get("routes") or []
    df = routes_to_df(routes)
    collected_at = data.get("collected_at") or datetime.now().isoformat()

    brt = datetime.now(timezone(timedelta(hours=-3)))
    collected_fmt = collected_at[:19].replace("T", " ") if collected_at else ""
    st.caption(f"Atualizado: {collected_fmt}")

    if df.empty:
        st.warning("Nenhuma rota no arquivo.")
        return

    total_routes = len(df)
    # KPIs serão calculados após o filtro
    pass

    # Insucessos (falhas)
    failed = 0
    if "failed" in df.columns:
        failed = int(df["failed"].sum())
    elif "Insucesso" in df.columns:
        failed = int(df["Insucesso"].sum())
    else:
        failed = 0

    st.markdown("<div style='height:5px'></div>", unsafe_allow_html=True)

    bases = sorted(df["Base"].dropna().unique().tolist()) if "Base" in df.columns else []
    
    st.markdown("<div style='margin: 10px 0;'></div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([3, 3, 1], gap="medium")
    with c1:
        base_sel = st.multiselect("Base", bases, default=[], placeholder="Todas as bases")
        st.session_state["base_filter"] = base_sel
    # Mapeamento de status para nomes amigáveis
    STATUS_MAP = {
        "active": "EM ANDAMENTO",
        "started": "EM ANDAMENTO",
        "em andamento": "EM ANDAMENTO",
        "close": "FECHADA",
        "closed": "FECHADA",
        "concluida": "CONCLUÍDA",
        "concluída": "CONCLUÍDA",
        "completed": "CONCLUÍDA",
        "returning": "RETORNANDO PARA A ESTAÇÃO",
        "return": "RETORNANDO PARA A ESTAÇÃO",
        "retornando": "RETORNANDO PARA A ESTAÇÃO",
    }

    with c2:
        if "Status_Label" in df.columns:
            df["Status_Label"] = df["Status_Label"].astype(str).str.lower().map(lambda x: STATUS_MAP.get(x, x.upper()))
            status_opts = ["Todos"] + sorted(df["Status_Label"].dropna().unique().tolist())
        else:
            status_opts = ["Todos"]
        status_sel = st.selectbox("Status", status_opts)
    with c3:
        only_active = st.checkbox("Só ativas", value=False)

    df_view = df.copy()
    if base_sel and "Base" in df_view.columns:
        df_view = df_view[df_view["Base"].isin(base_sel)]
    if status_sel != "Todos" and "Status_Label" in df_view.columns:
        df_view = df_view[df_view["Status_Label"] == status_sel]
    if only_active and "Status_Label" in df_view.columns:
        df_view = df_view[df_view["Status_Label"].astype(str).str.lower().isin(["active", "started", "em andamento"])]

    # KPIs baseados no filtro
    active = len(df_view[df_view["Status"].astype(str).str.lower().isin(["active", "started", "em andamento"])]) if "Status" in df_view.columns else 0
    pending = int(df_view["Pendentes"].sum()) if "Pendentes" in df_view.columns else 0
    delivered = int(df_view["Entregues"].sum()) if "Entregues" in df_view.columns else 0
    total_pkgs = int(df_view["Total"].sum()) if "Total" in df_view.columns else (pending + delivered)
    failed = int(df_view["Insucessos"].sum()) if "Insucessos" in df_view.columns else 0
    success_rate = (delivered / total_pkgs * 100) if total_pkgs else 0
    avg_orh = df_view["ORH"].mean() if "ORH" in df_view.columns and df_view["ORH"].notna().any() else 0
    total_routes = len(df_view)
    bases_count = df_view["Base"].nunique() if "Base" in df_view.columns else 0

    cols = st.columns(7)
    kpis = [
        ("Rotas", f"{total_routes}", ""),
        ("Pendentes", f"{pending:,}", ""),
        ("Entregues", f"{delivered:,}", ""),
        ("Insucessos", f"{failed:,}", ""),
        ("Taxa Sucesso", f"{success_rate:.1f}%", ""),
        ("ORH Médio", format_orh(avg_orh) if avg_orh else "—", ""),
        ("Bases", f"{bases_count}", ""),
    ]
    for col, (label, value, sub) in zip(cols, kpis):
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">{label}</div>
                    <div class="kpi-value">{value}</div>
                    <div style="font-size:0.75rem; color:{MUTED}; margin-top:2px;">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if "ORH" in df_view.columns:
        df_view["ORH_num"] = pd.to_numeric(df_view["ORH"], errors="coerce")
        # Cálculo de projeção de término (entregas por hora)
        df_view["Tentativas"] = df_view["Entregues"].fillna(0) + df_view["Insucessos"].fillna(0)
        df_view["ORH_horas"] = df_view["ORH_num"] / 60.0  # converte minutos para horas
        df_view["Entregas_Hora"] = np.where(df_view["ORH_horas"] > 0, df_view["Tentativas"] / df_view["ORH_horas"], 0)
        # Tempo restante em horas = Pendentes / Entregas por hora
        df_view["Tempo_Restante_H"] = np.where(
            (df_view["Entregas_Hora"] > 0) & (df_view["Pendentes"] > 0),
            df_view["Pendentes"] / df_view["Entregas_Hora"],
            0
        )
        # Projeção total em minutos
        df_view["Projecao_min"] = df_view["ORH_num"] + (df_view["Tempo_Restante_H"] * 60)
        df_view["Projeção"] = df_view["Projecao_min"].apply(lambda x: format_orh(x) if pd.notna(x) and x > 0 else "—")
        df_view["ORH"] = df_view["ORH"].apply(format_orh)

    show_cols = [c for c in ["ID", "Cluster", "Base", "Status_Label", "Motorista", "Placa", "Pendentes", "Entregues", "Insucessos", "Total", "ORH", "Projeção"] if c in df_view.columns]
    df_show = df_view[show_cols].sort_values("Pendentes", ascending=False) if "Pendentes" in df_view.columns else df_view[show_cols]
    # Torna ID clicável para abrir no Mercado Livre
    if "ID" in df_show.columns:
        df_show["ID"] = df_show["ID"].apply(lambda x: f"https://envios.adminml.com/logistics/monitoring-distribution/detail/{x}")
    if "AMB_AP" not in df_show.columns:
        df_show["AMB_AP"] = False
    edited = st.data_editor(
        df_show,
        width='stretch',
        height=480,
        hide_index=True,
        column_config={
            "ID": st.column_config.LinkColumn("ID", display_text=r"(\d+)$"),
            "AMB_AP": st.column_config.CheckboxColumn("AMB/AP", help="Ambulância ou Apoio"),
        },
        disabled=[c for c in df_show.columns if c != "AMB_AP"],
    )

    # Mapa de trajeto GPS
    st.markdown('<div class="section">Trajeto GPS</div>', unsafe_allow_html=True)
    # Filtra rotas por base selecionada
    base_filter = st.session_state.get("base_filter", [])
    if base_filter:
        routes_filtered = [r for r in routes if r.get("facility_id") in base_filter or r.get("service_center_id") in base_filter]
    else:
        routes_filtered = routes
    routes_with_gps = [r for r in routes_filtered if r.get("gps_trace")]
    if routes_with_gps:
        route_opts = {f"{r.get('driver', {}).get('name', 'N/A')} - {r.get('id')}": r for r in routes_with_gps}
        selected = st.selectbox("Selecione a rota", list(route_opts.keys()))
        if selected:
            coords = route_opts[selected].get("gps_trace", [])
            if coords and len(coords) > 1:
                try:
                    import folium
                    from streamlit_folium import st_folium
                    center = coords[len(coords)//2]
                    m = folium.Map(location=center, zoom_start=13)
                    folium.PolyLine(coords, color="#FF6B00", weight=3).add_to(m)
                    # Paradas
                    stops = route_opts[selected].get("stops", [])
                    for s in stops:
                        color = "green" if s.get("delivered") else ("red" if s.get("failed") else "blue")
                        folium.CircleMarker(
                            [s["lat"], s["lng"]],
                            radius=8,
                            color=color,
                            fill=True,
                            fillColor=color,
                            popup=f"{s.get('seq')}: {s.get('address', '')[:30]}"
                        ).add_to(m)
                    folium.Marker(coords[0], popup="Início", icon=folium.Icon(color="green")).add_to(m)
                    folium.Marker(coords[-1], popup="Fim", icon=folium.Icon(color="red")).add_to(m)
                    st_folium(m, width=700, height=400)
                except ImportError:
                    st.warning("Instale: pip install folium streamlit-folium")
            else:
                st.info("Trajeto não disponível para esta rota.")
    else:
        st.info("Nenhuma rota com GPS coletado. Rode o coletor novamente.")
    
    st.markdown('<div class="section">Indicadores</div>', unsafe_allow_html=True)
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**Top ORH**")
        if "ORH" in df_view.columns and "Motorista" in df_view.columns:
            try:
                orh_df = df_view[["Motorista", "ORH_num"]].copy()
                orh_df = orh_df.dropna(subset=["ORH_num"])
                orh_df = orh_df.groupby("Motorista", as_index=False)["ORH_num"].max()
                if not orh_df.empty:
                    top = orh_df.nlargest(15, "ORH_num")
                    top["ORH_fmt"] = top["ORH_num"].apply(format_orh)
                    fig = px.bar(top, x="ORH_num", y="Motorista", orientation="h", color="ORH_num",
                                 color_continuous_scale=["#FED7AA", ORANGE], text="ORH_fmt")
                    fig.update_layout(showlegend=False, margin=dict(l=0,r=0,t=5,b=0), height=340,
                                      paper_bgcolor="white", plot_bgcolor="white")
                    fig.update_traces(textposition="outside")
                    st.plotly_chart(fig, width='stretch')
            except Exception:
                st.info("Sem dados de ORH para exibir.")
    with g2:
        st.markdown("**Rotas por Base**")
        if "Base" in df_view.columns:
            base_counts = df["Base"].value_counts().reset_index()
            base_counts.columns = ["Base", "Rotas"]
            fig2 = px.bar(base_counts.head(12), x="Base", y="Rotas", color="Rotas",
                          color_continuous_scale=["#FED7AA", ORANGE])
            fig2.update_layout(showlegend=False, margin=dict(l=0,r=0,t=5,b=0), height=340,
                               paper_bgcolor="white", plot_bgcolor="white")
            st.plotly_chart(fig2, width='stretch')

    # Análise de Insucessos (motivos reais)
    st.markdown('<div class="section">Insucessos por Tipo</div>', unsafe_allow_html=True)
    failure_counts = {}
    filtered_ids = set(df_view["ID"].tolist()) if "ID" in df_view.columns else set()
    for r in routes:
        if r.get("id") not in filtered_ids:
            continue
        for f in (r.get("failure_details") or []):
            label = f.get("label") or f.get("type") or "Outro"
            failure_counts[label] = failure_counts.get(label, 0) + 1
    if failure_counts:
        fail_df = pd.DataFrame([{"Tipo": k, "Quantidade": v} for k, v in sorted(failure_counts.items(), key=lambda x: -x[1])])
        fail_df = fail_df[~fail_df["Tipo"].isin(["Outro", "Outros motivos", "Roteamento incorreto", "PNR em rota"])]
        fig_fail = px.bar(fail_df, x="Tipo", y="Quantidade", color="Quantidade",
                          color_continuous_scale=["#FED7AA", "#FF6B00"])
        fig_fail.update_layout(showlegend=False, margin=dict(l=0,r=0,t=5,b=0), height=320,
                               paper_bgcolor="white", plot_bgcolor="white")
        st.plotly_chart(fig_fail, width='stretch')
        st.dataframe(fail_df, width='stretch', hide_index=True)
    else:
        st.info("Nenhum motivo de insucesso detalhado encontrado. Rode o coletor novamente para buscar os detalhes das rotas.")

    if not df.empty:
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Rotas")
        st.download_button("Baixar Excel", data=buffer.getvalue(),
                           file_name=f"attitude_rotas_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")



def enriquecer_metricas_risco(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula projeção de término, entregas/hora e risco."""
    d = df.copy()
    for col in ["Pendentes", "Entregues", "Insucessos", "Total"]:
        if col in d.columns:
            d[col] = pd.to_numeric(d[col], errors="coerce").fillna(0)
    d["ORH_num"] = pd.to_numeric(d.get("ORH", 0), errors="coerce").fillna(0)
    
    # Entregas por hora (SPH)
    orh_horas = d["ORH_num"] / 60.0
    d["Entregas_H"] = np.where(orh_horas > 0, d["Entregues"] / orh_horas, 0)
    
    # Projeção de término: ORH atual + tempo para pendentes
    # Se não tem ritmo, usa média de 10 entregas/hora
    ritmo = np.where(d["Entregas_H"] > 0, d["Entregas_H"], 10)
    tempo_pendentes_min = np.where(d["Pendentes"] > 0, (d["Pendentes"] / ritmo) * 60, 0)
    d["Projecao_min"] = d["ORH_num"] + tempo_pendentes_min
    d["Projecao_Termino"] = d["Projecao_min"].apply(format_orh)
    
    # Risco de atingir 12h (720 min)
    d["Risco"] = np.where(
        d["Projecao_min"] >= 720, "ALTO",
        np.where(d["Projecao_min"] >= 600, "MÉDIO", "BAIXO")
    )
    
    # Nível de risco para KPIs
    d["Nivel_Risco"] = np.where(
        d["Projecao_min"] >= 720, "Crítico",
        np.where(d["ORH_num"] >= 600, "Atenção", "Normal")
    )
    d["ORH_h"] = orh_horas
    d["Efetividade_pct"] = np.where(d["Entregues"] + d["Insucessos"] > 0, 
                                     d["Entregues"] / (d["Entregues"] + d["Insucessos"]) * 100, 0)
    d["SPH"] = d["Entregas_H"]
    # Progresso (avanço da rota)
    d["Progresso_pct"] = np.where(d["Total"] > 0, ((d["Entregues"] + d["Insucessos"]) / d["Total"]) * 100, 0)
    # Efetividade (qualidade das tentativas)
    d["Efetividade_pct"] = np.where((d["Entregues"] + d["Insucessos"]) > 0, 
                                     (d["Entregues"] / (d["Entregues"] + d["Insucessos"])) * 100, 0)
    return d


def page_alertas():
    """Página de Alertas de Risco com KPIs avançados."""
    data = load_latest_data()
    if not data or not data.get("routes"):
        st.info("Nenhum dado disponível. Rode o coletor primeiro.")
        return
    
    routes = data.get("routes") or []
    df = routes_to_df(routes)
    if df.empty:
        st.warning("Nenhuma rota no arquivo.")
        return
    
    st.markdown('<div class="section">Alertas de Risco</div>', unsafe_allow_html=True)
    
    # Filtro de bases
    bases = sorted(df["Base"].dropna().unique().tolist()) if "Base" in df.columns else []
    base_sel = st.multiselect("Base", ["Todas"] + bases, default=["Todas"])
    if "Todas" not in base_sel and base_sel:
        df = df[df["Base"].isin(base_sel)]
        st.session_state["alert_bases"] = base_sel
    else:
        st.session_state["alert_bases"] = []
    
    # Enriquece métricas
    d = enriquecer_metricas_risco(df)
    
    # KPIs
    cols = st.columns(5)
    kpis = [
        ("Rotas Críticas", str(int((d["Nivel_Risco"] == "Crítico").sum()))),
        ("Efetividade", f"{d['Efetividade_pct'].mean():.1f}%"),
        ("Entregas/Hora", f"{d['SPH'].mean():.1f}"),
        ("ORH 10% piores", format_orh(d['ORH_num'].quantile(0.9))),
        ("Em Risco", str(int((d["Projecao_min"] >= 720).sum()))),
    ]
    for col, (label, value) in zip(cols, kpis):
        with col:
            st.metric(label, value)
    
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    
    # Tabela de risco
    st.markdown("**Fila de Ação**")
    risco_order = {"Crítico": 0, "Atenção": 1, "Normal": 2}
    d["risco_ordem"] = d["Nivel_Risco"].map(risco_order).fillna(2)
    d_sorted = d.sort_values(["risco_ordem", "Projecao_min"], ascending=[True, False]).head(20)
    d_show = d_sorted[["Nivel_Risco", "Base", "Motorista", "Projecao_Termino", "Entregas_H", "Risco"]].copy()
    d_show["Entregas_H"] = d_show["Entregas_H"].round(1)
    d_show.columns = ["Nível", "Base", "Motorista", "Projeção de Término", "Entregas/H", "Risco"]
    st.dataframe(d_show, width="stretch", hide_index=True)
    
    # Análise de Motorista
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    st.markdown("**Análise de Motorista**")
    if not d.empty:
        d_analise = d[["Motorista", "Base", "ORH_h", "Entregas_H", "Progresso_pct", "Efetividade_pct", "Nivel_Risco"]].copy()
        d_analise["ORH_h"] = d_analise["ORH_h"].round(1)
        d_analise["Entregas_H"] = d_analise["Entregas_H"].round(1)
        d_analise["Progresso_pct"] = d_analise["Progresso_pct"].round(1)
        d_analise["Efetividade_pct"] = d_analise["Efetividade_pct"].round(1)
        d_analise.columns = ["Motorista", "Base", "ORH (h)", "Entregas/H", "Progresso %", "Efetividade %", "Nível"]
        st.dataframe(d_analise.head(15), width="stretch", hide_index=True)
    
    # Gráfico de dispersão
    st.markdown("**Mapa de Risco**")
    if not d.empty:
        fig = px.scatter(d, x="ORH_h", y="Entregas_H", color="Nivel_Risco",
                        hover_name="Motorista", size="Total",
                        color_discrete_map={"Crítico": "#DC2626", "Atenção": "#F59E0B", "Normal": "#22C55E"})
        fig.add_vline(x=10, line_dash="dash", line_color="red")
        fig.update_layout(height=400, paper_bgcolor="white", plot_bgcolor="white")
        st.plotly_chart(fig, width="stretch")




def get_route_trace(route: dict) -> list:
    """Retorna trajeto GPS da rota (já coletado)."""
    return route.get("gps_trace") or []

def show_route_map(coords: list):
    """Exibe mapa com trajeto da rota."""
    if not coords:
        st.info("Trajeto GPS não disponível.")
        return
    import folium
    from streamlit_folium import st_folium
    if len(coords) < 2:
        return
    center = coords[len(coords)//2]
    m = folium.Map(location=center, zoom_start=13)
    folium.PolyLine(coords, color="#FF6B00", weight=3).add_to(m)
    folium.Marker(coords[0], popup="Início", icon=folium.Icon(color="green")).add_to(m)
    folium.Marker(coords[-1], popup="Fim", icon=folium.Icon(color="red")).add_to(m)
    st_folium(m, width=700, height=400)



def page_login():
    """Tela de entrada com efeito visual."""
    st.markdown("""
    <style>
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    .login-container {
        animation: fadeIn 0.8s ease-out;
        max-width: 400px;
        margin: 80px auto;
        text-align: center;
    }
    .login-logo {
        font-size: 2rem;
        font-weight: 700;
        color: #1E3A5F;
        margin-bottom: 8px;
    }
    .login-sub {
        color: #6B7280;
        margin-bottom: 32px;
    }
    </style>
    <div class="login-container">
        <div class="login-logo">ATTITUDE TRANSPORTES</div>
        <div class="login-sub">Sistema de Monitoramento</div>
    </div>
    """, unsafe_allow_html=True)
    
    with st.container():
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            nome = st.text_input("Seu nome", placeholder="Digite seu nome")
            cargo = st.text_input("Seu cargo", placeholder="Ex: Analista, Supervisor")
            base = st.selectbox("Sua base (opcional)", ["", "SPR8", "SPR10", "SRS1", "SRS2", "SRS3", "SRS4", "SRS5", "SRS7", "SRS8", "SRS9", "SRS10", "SRS12", "SPR1", "SPR2", "SPR3", "SPR4", "SPR6"])
            
            st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
            
            if st.button("Entrar no Sistema", type="primary", use_container_width=True):
                if nome:
                    st.session_state["user_name"] = nome
                    st.session_state["user_cargo"] = cargo
                    st.session_state["user_base"] = base
                    st.session_state["logged_in"] = True
                    save_user_session(nome, cargo, base)
                    st.rerun()
                else:
                    st.warning("Digite seu nome para entrar")


def main():
    # Verifica login (carrega do arquivo se existir)
    if not st.session_state.get("logged_in"):
        saved = load_user_session()
        if saved and saved.get("nome"):
            st.session_state["user_name"] = saved["nome"]
            st.session_state["user_cargo"] = saved.get("cargo", "")
            st.session_state["user_base"] = saved.get("base", "")
            st.session_state["logged_in"] = True
        else:
            page_login()
            return
    
    # Footer será adicionado no final
    # Header com sino
    data = load_latest_data()
    alerts = []
    # Pega filtro de base da sessão (se existir)
    selected_bases = st.session_state.get("alert_bases", [])
    if data and data.get("routes"):
        df_tmp = routes_to_df(data["routes"])
        if selected_bases and "Base" in df_tmp.columns:
            df_tmp = df_tmp[df_tmp["Base"].isin(selected_bases)]
        for _, row in df_tmp.iterrows():
            orh = row.get("ORH") or 0
            pending = row.get("Pendentes") or 0
            total = max(row.get("Total") or 1, 1)
            failed = row.get("Insucessos") or 0
            name = row.get("Motorista") or "—"
            if orh >= 600:
                alerts.append(f"ORH alto: {name} — {format_orh(orh)}")
            if pending / total >= 0.5 and orh >= 660:
                alerts.append(f"Pendentes: {name} — {int(pending)}/{int(total)}")
            if failed / total >= 0.2:
                alerts.append(f"Insucessos: {name} — {int(failed/total*100)}%")
    bell = "🔔" if alerts else "🔕"

    if alerts:
        with st.expander(f"{bell} Alertas ({len(alerts)})", expanded=False):
            for a in alerts[:15]:
                if a.startswith("ORH"):
                    st.error(a)
                elif a.startswith("Pendentes"):
                    st.warning(a)
                else:
                    st.info(a)

    # Header com logo, menu e alertas
    c_logo, c_menu, c_alert = st.columns([1.5, 2, 1])
    with c_logo:
        st.markdown(
            '<div class="att-header">'
            '<div class="att-header__logo">'
            '<span class="att-header__mark"></span>'
            '<span class="att-header__title">ATTITUDE TRANSPORTES</span>'
            '</div></div>',
            unsafe_allow_html=True,
        )
        user_name = st.session_state.get("user_name", "")
        if user_name:
            st.caption(f"👤 {user_name}")
    with c_menu:
        page = st.radio("Navegação", ["Monitoramento", "Alertas de Risco"], horizontal=True, label_visibility="collapsed")
    with c_alert:
        alert_count = len(st.session_state.get("alert_bases", [])) or 0
        if st.button(f"Alertas ({alert_count})"):
            st.session_state["go_alertas"] = True
            st.rerun()
    if page == "Monitoramento":
        page_monitoramento()
    else:
        page_alertas()


    

    st.markdown("<div style='text-align:center;color:#6B7280;font-size:0.75rem;margin-top:60px;padding:20px 0;border-top:1px solid #E5E7EB;'>© 2026 KAUAN IZAGUIRRY ABREU. Todos os direitos reservados.</div>", unsafe_allow_html=True)

# Auto-refresh a cada 5 minutos
import time
if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = time.time()
if time.time() - st.session_state.last_refresh > 300:
    st.session_state.last_refresh = time.time()
    st.rerun()


if __name__ == "__main__":
    main()