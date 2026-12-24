"""
Backup diário – salva todas as rotas e indicadores em Excel.
Roda à meia-noite (ou quando chamado).
"""
import json
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BACKUP = ROOT / "backups"
BACKUP.mkdir(exist_ok=True)

def format_orh(minutes):
    if pd.isna(minutes):
        return ""
    m = int(minutes)
    return f"{m // 60}h {m % 60:02d}min"

def main():
    brt = datetime.now(timezone(timedelta(hours=-3)))
    date_str = brt.strftime("%Y-%m-%d")
    
    src = DATA / "routes_latest.json"
    if not src.exists():
        print("Nenhum dado para backup.")
        return
    
    data = json.loads(src.read_text(encoding="utf-8"))
    routes = data.get("routes") or []
    
    # Copia o JSON
    dest_json = BACKUP / f"routes_{date_str}.json"
    shutil.copy(src, dest_json)
    
    # Gera Excel
    rows = []
    for r in routes:
        driver = r.get("driver") or {}
        counters = r.get("counters") or {}
        timing = r.get("timing") or {}
        rows.append({
            "ID": r.get("id"),
            "Cluster": r.get("cluster"),
            "Base": r.get("facility_id"),
            "Status": r.get("status"),
            "Motorista": driver.get("name") if isinstance(driver, dict) else driver,
            "Placa": (r.get("vehicle") or {}).get("license_plate"),
            "Pendentes": counters.get("pending", 0),
            "Entregues": counters.get("delivered", 0),
            "Insucessos": counters.get("not_delivered", 0),
            "Total": counters.get("total", 0),
            "ORH_min": timing.get("orh"),
            "ORH": format_orh(timing.get("orh")),
        })
    
    df = pd.DataFrame(rows)
    dest_xlsx = BACKUP / f"rotas_{date_str}.xlsx"
    df.to_excel(dest_xlsx, index=False, sheet_name="Rotas")
    
    print(f"[OK] Backup salvo: {dest_xlsx.name} ({len(df)} rotas)")

if __name__ == "__main__":
    main()
