"""Vagas.com.br scraper using Playwright."""
from __future__ import annotations

import re
import threading
import unicodedata
from typing import Callable

from playwright.sync_api import sync_playwright

from app.scrapers.utils.delays import delay_humano
from app.scrapers.utils.modalidade import detectar_modalidade

DEFAULT_KEYWORDS = ["desenvolvedor", "programador", "full-stack", "front-end", "back-end"]
BASE = "https://www.vagas.com.br"
TEXTO_SEM_RESULTADO = "Não encontramos resultados"

MAPA_NIVEL = {
    "júnior/trainee": "Júnior",
    "junior/trainee": "Júnior",
    "júnior": "Júnior",
    "junior": "Júnior",
    "pleno": "Pleno",
    "sênior": "Sênior",
    "senior": "Sênior",
    "estágio": "Estágio/Trainee",
    "estagio": "Estágio/Trainee",
    "trainee": "Estágio/Trainee",
}


def _slugify(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.split(",")[0].strip().lower())
    ascii_text = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")


def _normalizar_nivel(texto: str) -> str | None:
    return MAPA_NIVEL.get((texto or "").strip().lower())


def _extrair_cards(page, forcar_remota: bool = False) -> list[dict]:
    vagas: list[dict] = []
    for card in page.query_selector_all("li.vaga"):
        titulo_el = card.query_selector("h2.cargo")
        if not titulo_el:
            continue
        link_el = card.query_selector("a.link-detalhes-vaga")
        empresa_el = card.query_selector("span.emprVaga")
        local_el = card.query_selector("div.vaga-local")
        nivel_el = card.query_selector("span.nivelVaga")

        href = (link_el.get_attribute("href") if link_el else "") or ""
        link = href if href.startswith("http") else BASE + href

        vaga = {
            "titulo": titulo_el.inner_text().strip(),
            "empresa": empresa_el.inner_text().strip() if empresa_el else "N/A",
            "localizacao": local_el.inner_text().strip() if local_el else "N/A",
            "modalidade": "Remota" if forcar_remota else detectar_modalidade(card.inner_text()),
            "data": "N/A",
            "link": link,
            "fonte": "Vagas.com.br",
        }
        nivel = _normalizar_nivel(nivel_el.inner_text() if nivel_el else "")
        if nivel:
            vaga["nivel"] = nivel
        vagas.append(vaga)
    return vagas


def _buscar(page, url: str, rotulo: str, max_pages: int, forcar_remota: bool, on_log, cancel_event) -> list[dict]:
    vagas: list[dict] = []
    for pg in range(1, max_pages + 1):
        if cancel_event and cancel_event.is_set():
            break
        url_pagina = f"{url}?pg={pg}" if pg > 1 else url
        on_log(f"[Vagas.com.br] {rotulo} — página {pg}...")
        try:
            page.goto(url_pagina, wait_until="commit", timeout=25000)
            page.wait_for_timeout(3500)
            if TEXTO_SEM_RESULTADO in page.inner_text("body"):
                break
            encontradas = _extrair_cards(page, forcar_remota)
            if not encontradas:
                break
            vagas += encontradas
        except Exception as exc:
            on_log(f"[Vagas.com.br] Erro ({rotulo}, pág {pg}): {exc}")
            break
        if not delay_humano(2.0, 4.5, cancel_event=cancel_event):
            break
    return vagas


def scrape_vagas_com_br(
    keywords: list[str] | None = None,
    location: str = "Florianópolis, SC",
    max_pages: int = 2,
    incluir_home_office: bool = True,
    on_log: Callable[[str], None] = print,
    cancel_event: threading.Event | None = None,
) -> list[dict]:
    todas: list[dict] = []
    links_vistos: set[str] = set()
    loc_slug = _slugify(location) or "florianopolis"
    kw_slugs = [_slugify(k) for k in (keywords or DEFAULT_KEYWORDS) if _slugify(k)]

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                locale="pt-BR",
            )
            page = context.new_page()

            buscas = [(f"{BASE}/vagas-de-{kw}-em-{loc_slug}", f"'{kw}' em {loc_slug}", False) for kw in kw_slugs]
            if incluir_home_office:
                buscas += [(f"{BASE}/vagas-de-{kw}-home-office", f"'{kw}' home office", True) for kw in kw_slugs]

            for url, rotulo, forcar_remota in buscas:
                if cancel_event and cancel_event.is_set():
                    break
                for vaga in _buscar(page, url, rotulo, max_pages, forcar_remota, on_log, cancel_event):
                    if vaga["link"] not in links_vistos:
                        links_vistos.add(vaga["link"])
                        todas.append(vaga)

            browser.close()
    except Exception as exc:
        on_log(f"[Vagas.com.br] Erro ao iniciar navegador: {exc}")

    on_log(f"[Vagas.com.br] Concluído: {len(todas)} vagas únicas.")
    return todas
