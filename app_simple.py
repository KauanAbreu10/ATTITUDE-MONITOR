import streamlit as st
import json
import urllib.request

st.set_page_config(page_title="ATTITUDE", layout="wide")
st.title("ATTITUDE TRANSPORTES")

try:
    url = "https://raw.githubusercontent.com/KauanAbreu10/ATTITUDE-MONITOR/main/data/routes_latest.json"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    
    routes = data.get("routes", [])
    st.success(f"Carregado: {len(routes)} rotas")
    
    if routes:
        st.write(f"Primeira rota: {routes[0].get('id', 'N/A')}")
        st.write(f"Motorista: {routes[0].get('driver', {}).get('name', 'N/A')}")
except Exception as e:
    st.error(f"Erro: {e}")
