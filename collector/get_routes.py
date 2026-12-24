#!/usr/bin/env python3
"""
ATTITUDE SYSTEM - Coletor de Rotas Last Mile (Mercado Livre)

Uso:
  python get_routes.py                  # Uma coleta
  python get_routes.py --loop           # Coleta a cada 5 minutos (contínuo)
  python get_routes.py --refresh        # Força renovação de sessão
  python get_routes.py --excel          # Gera Excel do dia
  python get_routes.py --excel-day 2026-12-21

Requisitos:
  pip install requests python-dotenv openpyxl
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import requests

BASE_URL = "https://envios.adminml.com"
ENDPOINT = f"{BASE_URL}/logistics/api/monitoring/get-routes-list"

ALL_FACILITIES = [
    "SRS1", "SRS2", "SRS3", "SRS4", "SRS5", "SRS7", "SRS8", "SRS9", "SRS10", "SRS12",
    "SPR1", "SPR2", "SPR3", "SPR4", "SPR6", "SPR8", "SPR10",
]

DEFAULT_PAYLOAD = {
    "serviceCenterId": ",".join(ALL_FACILITIES),
    "page": 1,
    "pageSize": 50,
    "siteId": "MLB",
    "order_by": "packages_pending",
}

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data"
ARCHIVE_DIR = OUTPUT_DIR / "archive"
HISTORY_DIR = OUTPUT_DIR / "history"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
HISTORY_DIR.mkdir(parents=True, exist_ok=True)

COOKIES_FILE = Path(__file__).resolve().parent / "cookies.json"
LATEST_FILE = OUTPUT_DIR / "routes_latest.json"
LOOP_INTERVAL_SECONDS = 5 * 60

DEFAULT_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://envios.adminml.com",
    "Referer": "https://envios.adminml.com/",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
}

DETAIL_ENDPOINT = f"{BASE_URL}/logistics/api/monitoring-route/route-detail"

FAILURE_TYPE_MAP = {
    "BUSINESS_CLOSED": "Negócio fechado",
    "BUYER_ABSENT": "Não havia ninguém no endereço",
    "INACCESSIBLE_ADDRESS": "Endereço inacessível",
    "REFUSED_BY_BUYER": "Recusado pelo cliente",
    "WRONG_ADDRESS": "Endereço incorreto",
    "BAD_ADDRESS": "Endereço incorreto",
    "NO_ONE_AT_ADDRESS": "Não havia ninguém no endereço",
    "CLOSED_BUSINESS": "Negócio fechado",
    "INACCESSIBLE_ADDRESS": "Endereço inacessível",
    "REFUSED": "Recusado pelo cliente",
    "OTHER": "Outros motivos",
}


def fetch_route_failures(cookies: dict[str, str], route_id: str | int) -> list[dict]:
    """Busca o detalhe da rota e extrai os motivos de insucesso."""
    url = f"{DETAIL_ENDPOINT}?routeId={route_id}&siteId=MLB"
    headers = DEFAULT_HEADERS.copy()
    headers["Accept"] = "application/json"
    try:
        resp = requests.get(url, cookies=cookies, headers=headers, timeout=30)
        if resp.status_code != 200:
            print(f"      [DEBUG] Status {resp.status_code} para rota {route_id}")
            return []
        data = resp.json()
        print(f"      [DEBUG] Rota {route_id}: failedRouteDetails={len(data.get('failedRouteDetails') or [])}")
        failures = []
        for item in data.get("failedRouteDetails") or []:
            case_type = item.get("caseType") or "OTHER"
            failures.append({
                "type": case_type,
                "label": FAILURE_TYPE_MAP.get(case_type, case_type),
                "shipment_id": item.get("shipmentId"),
                "message": item.get("message") or "",
                "status": item.get("statusId"),
            })
        return failures
    except Exception:
        return []



def load_cookies() -> dict[str, str]:
    if not COOKIES_FILE.exists():
        print(f"[ERRO] cookies.json nao encontrado. Rode: python session_manager.py")
        sys.exit(1)
    with open(COOKIES_FILE, encoding="utf-8") as f:
        cookies = json.load(f)
    if "session_id" not in cookies:
        print("[ERRO] session_id ausente. Renove a sessao.")
        sys.exit(1)
    return cookies


def ensure_session(force_refresh: bool = False) -> dict[str, str]:
    try:
        from session_manager import ensure_valid_session, check_session_valid, load_cookies_dict
    except ImportError:
        return load_cookies()
    if force_refresh:
        return ensure_valid_session(force_refresh=True)
    cookies = load_cookies_dict()
    if cookies and check_session_valid(cookies):
        return cookies
    print("[INFO] Sessao invalida -> renovando...")
    return ensure_valid_session(force_refresh=True)


def fetch_routes(cookies: dict[str, str], payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Coleta rotas em grupos de facilities (API rejeita lista muito grande)."""
    headers = DEFAULT_HEADERS.copy()
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Chamando API...")
    print(f"  Bases: {len(ALL_FACILITIES)} facilities (em grupos)")

    # Grupos menores que a API aceita
    facility_groups = [
        ["SPR8", "SPR10"],
        ["SRS1", "SRS2"],
        ["SRS3", "SRS4"],
        ["SRS5", "SRS7"],
        ["SRS8", "SRS9"],
        ["SRS10", "SRS12"],
        ["SPR1", "SPR2"],
        ["SPR3", "SPR4"],
        ["SPR6"],
    ]

    all_routes = []
    for group in facility_groups:
        group_str = ",".join(group)
        print(f"  -> Grupo: {group_str}")
        payload = {
            "serviceCenterId": group_str,
            "page": 1,
            "pageSize": 50,
            "siteId": "MLB",
            "order_by": "packages_pending",
        }
        page = 1
        while True:
            payload["page"] = page
            response = requests.post(ENDPOINT, json=payload, cookies=cookies, headers=headers, timeout=45)
            if response.status_code in (401, 403):
                print("[ERRO] Sessao expirada. Rode: python session_manager.py --force")
                response.raise_for_status()
            if response.status_code != 200:
                print(f"[ERRO] Status {response.status_code} no grupo {group_str}: {response.text[:300]}")
                break
            data = response.json()
            routes = data.get("routes") or []
            pagination = data.get("pagination") or {}
            all_routes.extend(routes)
            has_next = pagination.get("hasNext", False)
            print(f"     Pagina {page}: +{len(routes)}")
            if not has_next or not routes or page >= 10:
                break
            page += 1

    # Remove duplicatas por id
    seen = set()
    unique = []
    for r in all_routes:
        rid = r.get("id")
        if rid and rid not in seen:
            seen.add(rid)
            unique.append(r)

    print(f"  Total unico: {len(unique)} rotas")
    return {"routes": unique, "pagination": {"totalDocuments": len(unique)}}


def normalize_percent(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).replace(",", "."))
    except (ValueError, TypeError):
        return None


def extract_route_summary(route: dict[str, Any]) -> dict[str, Any]:
    driver = route.get("driver") or {}
    vehicle = route.get("vehicle") or {}
    counters = route.get("counters") or {}
    shipment = route.get("shipmentData") or {}
    timing = route.get("timingData") or {}
    planned = route.get("plannedRoute") or {}
    flags = route.get("flags") or {}

    alerts = []
    for key, data in [
        ("commercial_stop_pending", route.get("commercialStopPending")),
        ("delayed_route", route.get("delayedRoute")),
        ("pending_sack_delivery", route.get("pendingSackDelivery")),
        ("od_route_dispatch_delayed", route.get("odRouteDispatchDelayed")),
        ("delayed_stemout", route.get("delayedStemout")),
        ("login_delayed", route.get("loginDelayed")),
        ("first_beep_delayed", route.get("firstBeepDelayed")),
        ("inactivity_vehicle", route.get("inactivityVehicle")),
    ]:
        if data and data.get("alert"):
            alerts.append({
                "type": key,
                "status": data.get("status") or data.get("commercialStatus"),
                "priority": data.get("priority", 0),
            })

    out_range = flags.get("outRangeDelivery") or {}
    if out_range.get("delivered") or out_range.get("notDelivered"):
        alerts.append({"type": "out_range_delivery", "priority": 4, "status": "active"})

    fdi = flags.get("failedDeliveryIndex") or {}
    if fdi.get("shouldDisplayBadge"):
        alerts.append({"type": "failed_delivery_index", "priority": 3, "status": "active", "percent": fdi.get("percent")})

    if flags.get("hasAmbulance"):
        alerts.append({"type": "has_ambulance", "priority": 5, "status": "active"})

    return {
        "id": route.get("id"),
        "cluster": route.get("cluster") or "—",
        "is_unplanned": route.get("isUnplannedRoute", False),
        "status": route.get("status"),
        "substatus": route.get("substatus"),
        "init_date": route.get("initDate"),
        "final_date": route.get("finalDate") or None,
        "facility_id": route.get("facilityId"),
        "service_center_id": route.get("serviceCenterId"),
        "carrier": route.get("carrier"),
        "carrier_id": route.get("carrierId"),
        "route_performance_score": route.get("routePerformanceScore"),
        "cycle_name": planned.get("cycleName") or "—",
        "progress_percent": normalize_percent(planned.get("progressPercent")),
        "planned_duration_min": planned.get("duration"),
        "planned_distance_km": planned.get("distance"),
        "driver": {
            "id": driver.get("driverId"),
            "name": driver.get("driverName"),
            "claims": driver.get("driverClaims"),
            "contact_rate": driver.get("contactRate"),
            "loyalty": (driver.get("loyalty") or {}).get("name"),
        },
        "vehicle": {
            "license": vehicle.get("license"),
            "description": vehicle.get("description"),
        },
        "counters": {
            "total": counters.get("total") or 0,
            "delivered": counters.get("delivered") or 0,
            "pending": counters.get("pending") or 0,
            "not_delivered": counters.get("notDelivered") or 0,
        },
        "shipment": {
            "spr": shipment.get("spr") or 0,
            "delivered": shipment.get("delivered") or 0,
            "failed_deliveries": shipment.get("failedDeliveries") or 0,
        },
        "timing": {
            "orh": timing.get("orh") or 0,
            "ozh": timing.get("ozh") or 0,
            "stem_out": timing.get("stemOut") or 0,
            "stem_in": timing.get("stemIn") or 0,
        },
        "alerts": alerts,
        "alert_count": len(alerts),
        "max_priority": max((a.get("priority", 0) for a in alerts), default=0),
        "warnings_quantity": route.get("warningsQuantity", 0),
        "is_new_alert": route.get("isNewAlert", False),
        "failure_details": route.get("failure_details") or [],
        "failure_count": route.get("failure_count") or 0,
    }


def process_response(data: dict[str, Any]) -> dict[str, Any]:
    routes = [extract_route_summary(r) for r in (data.get("routes") or [])]
    active = [r for r in routes if r["status"] == "active"]
    closed = [r for r in routes if r["status"] == "close"]

    # Coleta GPS e paradas de rotas de todas as bases (5 por base)
    gps_cookies = load_cookies()
    from collections import defaultdict
    by_facility = defaultdict(list)
    for r in active:
        fac = r.get("facility_id") or "UNKNOWN"
        by_facility[fac].append(r)
    
    routes_for_gps = []
    for fac, fac_routes in by_facility.items():
        routes_for_gps.extend(fac_routes[:5])  # 5 por base
    
    print(f"  Buscando GPS de {len(routes_for_gps)} rotas ({len(by_facility)} bases)...")
    import time
    for i, r in enumerate(routes_for_gps):
        if i > 0 and i % 3 == 0:
            time.sleep(5)  # Pausa de 5s a cada 3 rotas
        gps = get_route_trace(r["id"], gps_cookies)
        r["gps_trace"] = gps
        detail = get_route_detail(r["id"], gps_cookies)
        if detail:
            r["stops"] = extract_stops(detail)
        if gps:
            print(f"    [{r.get('facility_id')}] Rota {r['id']}: {len(gps)} pontos GPS")
    
    high_priority_alerts = []
    for r in routes:
        for a in r["alerts"]:
            if a.get("priority", 0) >= 4:
                high_priority_alerts.append({
                    "route_id": r["id"],
                    "cluster": r["cluster"],
                    "driver": r["driver"]["name"],
                    "facility": r["facility_id"],
                    **a,
                })

    orh_ranking = sorted(
        [{
            "driver": r["driver"]["name"],
            "driver_id": r["driver"]["id"],
            "cluster": r["cluster"],
            "facility": r["facility_id"],
            "license": r["vehicle"]["license"],
            "orh": r["timing"]["orh"],
            "ozh": r["timing"]["ozh"],
            "pending": r["counters"]["pending"],
            "delivered": r["counters"]["delivered"],
        } for r in active if r["timing"]["orh"]],
        key=lambda x: -x["orh"],
    )

    now = datetime.now(timezone.utc)
    summary = {
        "collected_at": now.isoformat(),
        "collected_date": now.strftime("%Y-%m-%d"),
        "total_routes": len(routes),
        "active_routes": len(active),
        "closed_routes": len(closed),
        "total_pending_packages": sum(r["counters"]["pending"] for r in routes),
        "total_delivered_packages": sum(r["counters"]["delivered"] for r in routes),
        "total_spr": sum(r["shipment"]["spr"] for r in routes),
        "total_failed_deliveries": sum(r["shipment"]["failed_deliveries"] for r in routes),
        "routes_with_alerts": sum(1 for r in routes if r["alerts"]),
        "high_priority_alerts_count": len(high_priority_alerts),
        "facilities": sorted({r["facility_id"] for r in routes if r["facility_id"]}),
    }

    return {
        "summary": summary,
        "high_priority_alerts": high_priority_alerts,
        "orh_ranking_active": orh_ranking,
        "routes": routes,
    }


def save_output(processed: dict[str, Any]) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    day = datetime.now().strftime("%Y-%m-%d")

    out_file = OUTPUT_DIR / f"routes_{ts}.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(processed, f, ensure_ascii=False, indent=2)

    with open(LATEST_FILE, "w", encoding="utf-8") as f:
        json.dump(processed, f, ensure_ascii=False, indent=2)

    hist_file = HISTORY_DIR / f"history_{day}.jsonl"
    snapshot = {
        "ts": processed["summary"]["collected_at"],
        "summary": processed["summary"],
        "orh_top5": (processed.get("orh_ranking_active") or [])[:5],
        "alerts_count": len(processed.get("high_priority_alerts") or []),
    }
    with open(hist_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(snapshot, ensure_ascii=False) + "\n")

    print(f"[OK] Salvo: {out_file.name} + routes_latest.json")
    return out_file


def archive_previous_day() -> None:
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    y_compact = yesterday.replace("-", "")
    day_archive = ARCHIVE_DIR / yesterday
    day_archive.mkdir(parents=True, exist_ok=True)
    moved = 0
    for f in OUTPUT_DIR.glob(f"routes_{y_compact}*.json"):
        f.rename(day_archive / f.name)
        moved += 1
    hist = HISTORY_DIR / f"history_{yesterday}.jsonl"
    if hist.exists():
        hist.rename(day_archive / hist.name)
        moved += 1
    if moved:
        print(f"[ARCHIVE] {moved} arquivo(s) de {yesterday} -> archive/{yesterday}/")


def export_day_to_excel(day: str | None = None) -> Path | None:
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
    except ImportError:
        print("[AVISO] pip install openpyxl")
        return None

    day = day or datetime.now().strftime("%Y-%m-%d")
    day_compact = day.replace("-", "")
    routes = []

    if day == datetime.now().strftime("%Y-%m-%d") and LATEST_FILE.exists():
        with open(LATEST_FILE, encoding="utf-8") as f:
            routes = (json.load(f)).get("routes") or []
    else:
        candidates = []
        if (ARCHIVE_DIR / day).exists():
            candidates += list((ARCHIVE_DIR / day).glob("routes_*.json"))
        candidates += list(OUTPUT_DIR.glob(f"routes_{day_compact}*.json"))
        if not candidates:
            # fallback sample
            sample = OUTPUT_DIR / "routes_sample.json"
            if sample.exists() and day == datetime.now().strftime("%Y-%m-%d"):
                with open(sample, encoding="utf-8") as f:
                    routes = (json.load(f)).get("routes") or []
            else:
                print(f"[AVISO] Sem dados para {day}")
                return None
        else:
            with open(sorted(candidates)[-1], encoding="utf-8") as f:
                routes = (json.load(f)).get("routes") or []

    if not routes:
        return None

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rotas"
    headers = [
        "ID", "Cluster", "Status", "Facility", "Ciclo", "Motorista", "Loyalty",
        "Placa", "Veiculo", "Pendentes", "Entregues", "Total", "SPR", "Falhas",
        "ORH", "OZH", "Progresso %", "Score", "Qtd Alertas", "Tipos Alerta",
    ]
    fill = PatternFill("solid", fgColor="F97316")
    font = Font(bold=True, color="FFFFFF")
    for col, h in enumerate(headers, 1):
        cell = ws.cell(1, col, h)
        cell.fill = fill
        cell.font = font

    for row_idx, r in enumerate(routes, 2):
        driver = r.get("driver") or {}
        vehicle = r.get("vehicle") or {}
        counters = r.get("counters") or {}
        shipment = r.get("shipment") or {}
        timing = r.get("timing") or {}
        alerts = r.get("alerts") or []
        if not isinstance(driver, dict):
            driver = {"name": driver}
        if not isinstance(vehicle, dict):
            vehicle = {"license": vehicle}

        vals = [
            r.get("id"), r.get("cluster"), r.get("status"),
            r.get("facility_id") or r.get("facility"),
            r.get("cycle_name") or r.get("cycle"),
            driver.get("name") or r.get("driver"),
            driver.get("loyalty") or r.get("loyalty"),
            vehicle.get("license") or r.get("license"),
            vehicle.get("description") or r.get("vehicle"),
            counters.get("pending") if counters else r.get("pending"),
            counters.get("delivered") if counters else r.get("delivered"),
            counters.get("total") if counters else r.get("total"),
            shipment.get("spr") if shipment else r.get("spr"),
            shipment.get("failed_deliveries") if shipment else r.get("failed"),
            timing.get("orh") if timing else r.get("orh"),
            timing.get("ozh") if timing else r.get("ozh"),
            r.get("progress_percent") or r.get("progress"),
            r.get("route_performance_score") or r.get("score"),
            r.get("alert_count") or len(alerts),
            ", ".join(a.get("type", "") for a in alerts),
        ]
        for col, v in enumerate(vals, 1):
            ws.cell(row_idx, col, v)

    for col in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = 14

    out_xlsx = OUTPUT_DIR / f"rotas_{day}.xlsx"
    wb.save(out_xlsx)
    print(f"[OK] Excel: {out_xlsx}")
    return out_xlsx


def print_summary(processed: dict[str, Any]) -> None:
    s = processed["summary"]
    print("\n" + "=" * 60)
    print("RESUMO – ATTITUDE TRANSPORTES")
    print("=" * 60)
    print(f"Coletado         : {s['collected_at']}")
    print(f"Rotas            : {s['total_routes']} (ativas {s['active_routes']}, concluidas {s['closed_routes']})")
    print(f"Pendentes        : {s['total_pending_packages']}")
    print(f"Entregues        : {s['total_delivered_packages']}")
    print(f"SPR / Falhas     : {s['total_spr']} / {s['total_failed_deliveries']}")
    print(f"Alertas prio     : {s['high_priority_alerts_count']}")
    print(f"Facilities       : {', '.join(s.get('facilities') or [])}")
    print("=" * 60)
    ranking = processed.get("orh_ranking_active") or []
    if ranking:
        print("\nTOP ORH (rotas ativas):")
        for i, r in enumerate(ranking[:5], 1):
            print(f"  {i}. {r['driver']:<28} ORH={r['orh']:>4} | {r['cluster']} | Pend={r['pending']}")


def enrich_with_failures(cookies: dict[str, str], routes: list[dict]) -> list[dict]:
    """Busca motivos de insucesso para rotas que têm falhas."""
    # Prioriza rotas com failed > 0 ou status ativo
    candidates = []
    for r in routes:
        failed = 0
        counters = r.get("counters") or {}
        if isinstance(counters, dict):
            failed = counters.get("notDelivered") or counters.get("failed") or 0
        if failed > 0 or str(r.get("status","")).lower() in ("active", "started"):
            candidates.append(r)
    # Limite de segurança para não estourar rate limit
    max_detail = min(len(candidates), 80)
    print(f"  Buscando detalhes de {max_detail} rotas (com falhas ou ativas)...")
    for i, r in enumerate(candidates[:max_detail]):
        rid = r.get("id")
        if not rid:
            continue
        failures = fetch_route_failures(cookies, rid)
        if failures:
            r["failure_details"] = failures
            r["failure_count"] = len(failures)
        time.sleep(0.5)
        if (i + 1) % 15 == 0:
            print(f"    {i+1}/{max_detail}")
    return routes


def run_once(force_refresh: bool = False) -> dict[str, Any]:
    archive_previous_day()
    cookies = ensure_session(force_refresh=force_refresh)
    raw = fetch_routes(cookies)
    routes = raw.get("routes") or []
    routes = enrich_with_failures(cookies, routes)
    raw["routes"] = routes
    processed = process_response(raw)
    save_output(processed)
    print_summary(processed)
    return processed




def extract_stops(route_detail: dict) -> list:
    """Extrai paradas com coordenadas do route-detail."""
    stops = []
    for s in route_detail.get("stops", []):
        addr = s.get("address", {})
        lat = addr.get("latitude")
        lng = addr.get("longitude")
        if lat and lng:
            stops.append({
                "seq": s.get("sequence"),
                "lat": lat,
                "lng": lng,
                "status": s.get("status"),
                "address": s.get("stopAddress", ""),
                "delivered": s.get("deliveredShipments", False),
                "failed": s.get("notDeliveredShipments", False),
            })
    return stops



def get_route_detail(route_id: int, cookies: dict) -> dict:
    """Busca detalhes da rota incluindo paradas."""
    url = f"https://envios.adminml.com/logistics/api/monitoring-route/route-detail?routeId={route_id}&siteId=MLB"
    try:
        r = requests.get(url, cookies=cookies, headers=DEFAULT_HEADERS, timeout=30)
        if r.status_code == 200:
            return r.json()
    except Exception as e:
        print(f"    [DETAIL] Erro rota {route_id}: {e}")
    return {}


def get_route_trace(route_id: int, cookies: dict, init_date: int = None, finish_date: int = None) -> list:
    """Busca trajeto GPS executado da rota."""
    import time
    now = int(time.time())
    init = init_date or (now - 86400 * 2)  # 2 dias atrás
    finish = finish_date or now
    url = f"https://envios.adminml.com/logistics/api/monitoring-route/trace?traceType=executed&routeId={route_id}&routeType=last_mile&initDate={init}&finishDate={finish}&siteId=MLB"
    try:
        r = requests.get(url, cookies=cookies, headers=DEFAULT_HEADERS, timeout=30)
        print(f"    [GPS] Rota {route_id}: status={r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"    [GPS] Keys: {list(data.keys())[:5]}")
            shapes = data.get("shapes", [])
            if shapes and len(shapes) > 0 and shapes[0]:
                print(f"    [GPS] Shapes[0] len: {len(shapes[0])}")
                return shapes[0]
            else:
                print(f"    [GPS] shapes type: {type(shapes)}, len: {len(shapes) if shapes else 0}")
        else:
            print(f"    [GPS] Rota {route_id}: {r.text[:100]}")
    except Exception as e:
        print(f"    [GPS] Erro rota {route_id}: {e}")
    return []


def main() -> None:
    parser = argparse.ArgumentParser(description="Coletor ATTITUDE SYSTEM")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--loop", action="store_true", help="Coleta a cada 5 min")
    parser.add_argument("--excel", action="store_true", help="Excel do dia atual")
    parser.add_argument("--excel-day", type=str, help="Excel de um dia YYYY-MM-DD")
    args = parser.parse_args()

    if args.check_only:
        try:
            from session_manager import check_session_valid
            sys.exit(0 if check_session_valid() else 1)
        except ImportError:
            sys.exit(1)

    if args.excel or args.excel_day:
        path = export_day_to_excel(args.excel_day)
        sys.exit(0 if path else 1)

    if args.loop:
        print(f"[LOOP] A cada {LOOP_INTERVAL_SECONDS // 60} min. Ctrl+C para parar.")
        while True:
            try:
                run_once(force_refresh=args.refresh)
                args.refresh = False
            except KeyboardInterrupt:
                print("\nParado pelo usuario.")
                break
            except Exception as e:
                print(f"[ERRO] {e}")
            print(f"\nProxima coleta em {LOOP_INTERVAL_SECONDS // 60} min...\n")
            time.sleep(LOOP_INTERVAL_SECONDS)
    else:
        run_once(force_refresh=args.refresh)


if __name__ == "__main__":
    main()
