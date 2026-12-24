# ATTITUDE SYSTEM – Last Mile

Monitoramento centralizado **Attitude Transportes** × Mercado Livre.

## Instalação (Windows)

```bash
cd attitude_system
pip install -r requirements.txt
```

## Dashboard

```bash
python -m streamlit run dashboard/app.py
```

Abre em http://localhost:8501

## Coletor (dados ao vivo)

```bash
# 1) Login (primeira vez / sessão expirada)
python collector/session_manager.py

# 2) Uma coleta
python collector/get_routes.py

# 3) Coleta automática a cada 5 minutos
python collector/get_routes.py --loop

# 4) Gerar Excel do dia
python collector/get_routes.py --excel
```

## O que tem agora

- **Todas as bases**: SRS1–12, SPR1–10 (não só SPR8/SPR10)
- **Atualização a cada 5 min** (`--loop`)
- **Arquivo do dia anterior** automático em `data/archive/AAAA-MM-DD/`
- **Download Excel** no dashboard (dia atual + dias arquivados)
- **Gráfico de evolução** do dia (pendentes, entregues, falhas)
- **Ranking ORH** dos motoristas com rotas ainda ativas
- **Performance** por motorista e por facility

## Pastas

```
data/
  routes_latest.json     ← sempre o mais recente
  routes_YYYYMMDD_*.json ← snapshots
  history/history_*.jsonl← pontos para gráficos
  archive/AAAA-MM-DD/    ← dias anteriores
  rotas_AAAA-MM-DD.xlsx  ← Excel gerado
```
