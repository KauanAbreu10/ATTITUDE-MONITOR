import streamlit as st
import json
import urllib.request

st.set_page_config(page_title="ATTITUDE", layout="wide")
st.title("ATTITUDE TRANSPORTES")
st.caption("Monitoramento Last Mile")

with st.spinner("Carregando dados..."):
    try:
        url = "https://raw.githubusercontent.com/KauanAbreu10/ATTITUDE-MONITOR/main/data/routes_latest.json"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        
        routes = data.get("routes", [])
        st.success(f"Total: {len(routes)} rotas")
        
        # Resumo
        if routes:
            ativas = sum(1 for r in routes if r.get("status") != "CONCLUIDA")
            st.metric("Rotas ativas", ativas)
            
            # Primeiras 5
            st.subheader("Primeiras rotas")
            for r in routes[:5]:
                driver = r.get("driver", {})
                name = driver.get("name", "N/A") if isinstance(driver, dict) else str(driver)
                st.write(f"- {name} | {r.get('cluster', 'N/A')} | {r.get('status', 'N/A')}")
    except Exception as e:
        st.error(f"Erro: {type(e).__name__}: {e}")
