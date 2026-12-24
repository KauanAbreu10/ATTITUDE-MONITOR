import streamlit as st
import json
import urllib.request

st.set_page_config(page_title="ATTITUDE", layout="wide")
st.title("ATTITUDE TRANSPORTES")
st.caption("Monitoramento Last Mile")

@st.cache_data(ttl=300)
def load_data():
    url = "https://raw.githubusercontent.com/KauanAbreu10/ATTITUDE-MONITOR/main/data/routes_latest.json"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))

try:
    with st.spinner("Carregando dados (pode demorar)..."):
        data = load_data()
    
    routes = data.get("routes", [])[:100]  # Limita a 100 rotas
    st.success(f"Mostrando {len(routes)} rotas")
    
    # KPIs
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Rotas", len(routes))
    with col2:
        ativas = sum(1 for r in routes if r.get("status") not in ["CONCLUIDA", "FECHADA"])
        st.metric("Ativas", ativas)
    with col3:
        st.metric("Coletado", data.get("collected_at", "N/A")[:19])
    
    # Tabela
    if routes:
        st.subheader("Rotas")
        rows = []
        for r in routes[:50]:
            driver = r.get("driver", {})
            name = driver.get("name", "N/A") if isinstance(driver, dict) else str(driver)[:30]
            rows.append({
                "ID": r.get("id"),
                "Cluster": r.get("cluster", ""),
                "Motorista": name,
                "Status": r.get("status", ""),
            })
        st.dataframe(rows, use_container_width=True)

except Exception as e:
    st.error(f"Erro ao carregar: {e}")
    st.info("O arquivo de dados pode ser muito grande para o Streamlit Cloud gratuito.")
