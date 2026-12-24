#!/usr/bin/env python3
"""
ATTITUDE SYSTEM – Gerenciador de Sessão (Playwright)

Responsável por:
1. Abrir o portal envios.adminml.com
2. Permitir login (manual ou semi-automatizado)
3. Extrair cookies válidos após autenticação
4. Salvar em cookies.json para o coletor usar

Uso rápido:
  python session_manager.py                  # Abre navegador para login manual
  python session_manager.py --headless       # Tenta login automático (se .env configurado)
  python session_manager.py --check          # Verifica se cookies atuais ainda são válidos

Requisitos:
  pip install playwright python-dotenv
  playwright install chromium
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Paths & config
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
COOKIES_FILE = BASE_DIR / "cookies.json"
ENV_FILE = BASE_DIR.parent / ".env"

load_dotenv(ENV_FILE)

PORTAL_URL = "https://envios.adminml.com"
MONITORING_URL = "https://envios.adminml.com/logistics/monitoring"  # ajuste se a URL real for diferente
LOGIN_TIMEOUT_MS = 120_000  # 2 minutos para login manual
API_CHECK_URL = "https://envios.adminml.com/logistics/api/monitoring/get-routes-list"

# Credenciais (opcional – preferir .env)
ML_USER = os.getenv("ML_USER", "")
ML_PASSWORD = os.getenv("ML_PASSWORD", "")


# ---------------------------------------------------------------------------
# Playwright helpers
# ---------------------------------------------------------------------------

def _import_playwright():
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except ImportError:
        print("[ERRO] Playwright não instalado.")
        print("  pip install playwright")
        print("  playwright install chromium")
        sys.exit(1)


def save_cookies(cookies: list[dict[str, Any]]) -> None:
    """Converte lista de cookies do Playwright para o formato dict do requests e salva."""
    cookie_dict = {c["name"]: c["value"] for c in cookies}
    with open(COOKIES_FILE, "w", encoding="utf-8") as f:
        json.dump(cookie_dict, f, indent=2, ensure_ascii=False)
    print(f"[OK] Cookies salvos em: {COOKIES_FILE}")
    print(f"     Total de cookies: {len(cookie_dict)}")
    important = ["session_id", "_mldataSessionId", "_csrf", "lm_user_id"]
    present = [k for k in important if k in cookie_dict]
    print(f"     Cookies importantes presentes: {present}")


def load_cookies_dict() -> dict[str, str] | None:
    if not COOKIES_FILE.exists():
        return None
    with open(COOKIES_FILE, encoding="utf-8") as f:
        return json.load(f)


def check_session_valid(cookies: dict[str, str] | None = None) -> bool:
    """Faz um POST leve para verificar se a sessão ainda é válida."""
    import requests

    cookies = cookies or load_cookies_dict()
    if not cookies:
        print("[CHECK] Nenhum cookie encontrado.")
        return False

    payload = {
        "serviceCenterId": "SPR8,SPR10",
        "page": 1,
        "pageSize": 5,
        "siteId": "MLB",
        "order_by": "packages_pending",
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": PORTAL_URL,
        "Referer": PORTAL_URL + "/",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
    }

    try:
        resp = requests.post(
            API_CHECK_URL,
            json=payload,
            cookies=cookies,
            headers=headers,
            timeout=20,
        )
        if resp.status_code == 200:
            data = resp.json()
            total = (data.get("pagination") or {}).get("totalDocuments", "?")
            print(f"[CHECK] Sessão VÁLIDA (status 200). Rotas retornadas: {total}")
            return True
        else:
            print(f"[CHECK] Sessão INVÁLIDA (status {resp.status_code})")
            return False
    except Exception as e:
        print(f"[CHECK] Erro ao validar sessão: {e}")
        return False


def refresh_session(
    headless: bool = False,
    manual: bool = True,
    timeout_ms: int = LOGIN_TIMEOUT_MS,
) -> dict[str, str]:
    """
    Abre o navegador, permite login e salva cookies.

    - manual=True  → usuário faz login manualmente (recomendado para portais com SSO/2FA)
    - manual=False → tenta preencher usuário/senha se ML_USER e ML_PASSWORD estiverem no .env
    """
    sync_playwright = _import_playwright()

    print("=" * 60)
    print("ATTITUDE SYSTEM – Renovação de Sessão")
    print("=" * 60)
    print(f"Portal : {PORTAL_URL}")
    print(f"Modo   : {'headless' if headless else 'headed'} | {'manual' if manual else 'auto'}")
    print()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            viewport={"width": 1400, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            locale="pt-BR",
        )
        page = context.new_page()

        print("[1] Abrindo portal...")
        page.goto(PORTAL_URL, wait_until="domcontentloaded", timeout=60_000)

        if manual or not (ML_USER and ML_PASSWORD):
            print()
            print(">>> Faça o login manualmente no navegador que abriu.")
            print(">>> Após logar e chegar na tela de Monitoramento Last Mile,")
            print(">>> volte aqui e pressione ENTER.")
            print()
            try:
                input("Pressione ENTER quando estiver logado... ")
            except EOFError:
                # Ambiente sem stdin interativo
                print("Aguardando 60s para login manual...")
                time.sleep(60)
        else:
            print("[2] Tentando login automático...")
            # Seletores genéricos – ajuste conforme a tela real de login
            try:
                # Exemplo de fluxo comum (pode precisar de ajuste)
                page.fill('input[type="email"], input[name="user"], input[name="username"], #user', ML_USER, timeout=10_000)
                page.fill('input[type="password"], input[name="password"], #password', ML_PASSWORD)
                page.click('button[type="submit"], input[type="submit"], button:has-text("Entrar"), button:has-text("Login")')
                page.wait_for_load_state("networkidle", timeout=30_000)
            except Exception as e:
                print(f"[AVISO] Login automático falhou ({e}). Alternando para modo manual.")
                print(">>> Complete o login no navegador e pressione ENTER.")
                try:
                    input("Pressione ENTER quando estiver logado... ")
                except EOFError:
                    time.sleep(60)

        # Tenta ir para a página de monitoramento para garantir cookies de contexto
        print("[3] Navegando para área de monitoramento...")
        try:
            page.goto(MONITORING_URL, wait_until="domcontentloaded", timeout=30_000)
            time.sleep(2)
        except Exception:
            print("[AVISO] Não foi possível navegar diretamente para MONITORING_URL.")
            print("        Continuando com a página atual...")

        print("[4] Extraindo cookies...")
        cookies = context.cookies()
        save_cookies(cookies)

        browser.close()

    # Valida imediatamente
    print()
    print("[5] Validando sessão recém-criada...")
    valid = check_session_valid()
    if not valid:
        print("[AVISO] A validação via API falhou. Verifique se o login foi bem-sucedido")
        print("        e se a URL de monitoramento está correta.")
    return load_cookies_dict() or {}


def ensure_valid_session(force_refresh: bool = False) -> dict[str, str]:
    """
    Garante que temos cookies válidos.
    Se force_refresh=True ou sessão inválida → abre Playwright para renovar.
    """
    cookies = load_cookies_dict()
    if not force_refresh and cookies and check_session_valid(cookies):
        return cookies

    print("[INFO] Sessão inválida ou refresh forçado. Iniciando renovação...")
    return refresh_session(headless=False, manual=True)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Gerenciador de sessão ATTITUDE SYSTEM")
    parser.add_argument("--headless", action="store_true", help="Rodar navegador em modo headless")
    parser.add_argument("--auto", action="store_true", help="Tentar login automático (requer ML_USER/ML_PASSWORD no .env)")
    parser.add_argument("--check", action="store_true", help="Apenas verificar se a sessão atual é válida")
    parser.add_argument("--force", action="store_true", help="Forçar renovação mesmo se sessão estiver válida")
    args = parser.parse_args()

    if args.check:
        ok = check_session_valid()
        sys.exit(0 if ok else 1)

    if args.force or not check_session_valid():
        refresh_session(headless=args.headless, manual=not args.auto)
    else:
        print("[OK] Sessão já está válida. Use --force para renovar mesmo assim.")


if __name__ == "__main__":
    main()
