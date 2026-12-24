# ATTITUDE SYSTEM – Resumo do Projeto

## Funcionalidades Implementadas

### Coleta de Dados
- Coleta automática de rotas do Mercado Livre
- Suporte a todas as bases (SRS1-12, SPR1-10)
- Coleta de detalhes de falhas/insucessos
- Coleta de trajeto GPS (trace)
- Coleta de paradas com coordenadas

### Dashboard
- Tela de login com nome, cargo e base
- Monitoramento de rotas em tempo real
- KPIs: Rotas, Pendentes, Entregues, Insucessos, Taxa Sucesso, ORH, Bases
- Tabela de rotas com filtros
- Mapa GPS com paradas coloridas
- Alertas de risco (ORH alto, pendentes, insucessos)
- Ranking de motoristas por ORH
- Gráficos de evolução

### Alertas de Risco
- Projeção de término (ORH + pendentes)
- Entregas por hora
- Nível de risco (Crítico/Atenção/Normal)
- Fila de ação priorizada
- Análise de motorista

### Automação
- Loop de coleta a cada 5 minutos
- Backup automático à meia-noite
- Arquivo de dias anteriores

## Como Usar

1. Instalar dependências:
   ```
   pip install -r requirements.txt
   ```

2. Login (primeira vez):
   ```
   python collector/session_manager.py
   ```

3. Coletar dados:
   ```
   python collector/get_routes.py
   ```

4. Abrir dashboard:
   ```
   python -m streamlit run dashboard/app.py
   ```

## Estrutura

```
attitude_system/
├── collector/
│   ├── get_routes.py      # Coletor principal
│   ├── session_manager.py # Login/sessão
│   └── backup_diario.py   # Backup meia-noite
├── dashboard/
│   └── app.py             # Dashboard Streamlit
├── data/                  # Dados coletados
├── INICIAR_DASHBOARD.bat  # Atalho dashboard
├── INICIAR_SISTEMA.bat    # Atalho sistema completo
├── BACKUP_MEIA_NOITE.bat  # Atalho backup
└── requirements.txt       # Dependências
```

## Criado por
KAUAN IZAGUIRRY ABREU
© 2026
