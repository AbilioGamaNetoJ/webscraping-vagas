"""Indeed Brasil scraper using Playwright + Stealth."""
from __future__ import annotations

import threading
from typing import Callable

from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

from app.scrapers.utils.delays import delay_humano
from app.scrapers.utils.modalidade import detectar_modalidade

BASE = "https://br.indeed.com"
DEFAULT_KEYWORDS = [
    "desenvolvedor full stack",
    "desenvolvedor frontend",
    "desenvolvedor backend",
]

TEXTOS_BLOQUEIO = [
    "just a moment",
    "um momento",
    "attention required",
    "access to this page has been denied",
    "solicitação bloqueada",
    "solicitacao bloqueada",
    "request blocked",
    "o sistema bloqueou você",
]


def _pagina_bloqueada(page) -> bool:
    titulo = page.title().lower()
    if any(t in titulo for t in TEXTOS_BLOQUEIO):
        return True
    return "bloqueou você" in page.inner_text("body").lower()


def _extrair_cards(page) -> list[dict]:
    vagas: list[dict] = []
    cards = page.query_selector_all("div.job_seen_beacon")
    if not cards:
        cards = page.query_selector_all("div[data-testid='slider_item']")
    if not cards:
        cards = page.query_selector_all("td.resultContent")

    for card in cards:
        titulo_el = card.query_selector("h3.jobTitle, h2.jobTitle")
        link_el = card.query_selector("a.jcs-JobTitle, h2.jobTitle a, h3.jobTitle a, a[data-testid='jobTitle']")
        empresa_el = card.query_selector("span[data-testid='company-name'], span.companyName")
        local_el = card.query_selector("div[data-testid='text-location'], div.companyLocation")
        data_el = card.query_selector("span[data-testid='myJobsStateDate'], span.date")
        if not titulo_el:
            continue

        href = (link_el.get_attribute("href") if link_el else "") or ""
        link = href if href.startswith("http") else BASE + href

        vagas.append({
            "titulo": titulo_el.inner_text().strip(),
            "empresa": empresa_el.inner_text().strip() if empresa_el else "N/A",
            "localizacao": local_el.inner_text().strip() if local_el else "N/A",
            "modalidade": detectar_modalidade(card.inner_text()),
            "data": data_el.inner_text().strip() if data_el else "N/A",
            "link": link,
            "fonte": "Indeed",
        })
    return vagas


def scrape_indeed(
    keywords: list[str] | None = None,
    location: str = "Florianópolis, SC",
    max_pages: int = 2,
    on_log: Callable[[str], None] = print,
    cancel_event: threading.Event | None = None,
) -> list[dict]:
    todas: list[dict] = []
    links_vistos: set[str] = set()
    kw_list = [k.strip() for k in (keywords or DEFAULT_KEYWORDS) if k.strip()]

    try:
        with Stealth().use_sync(sync_playwright()) as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                locale="pt-BR",
            )
            page = context.new_page()

            for keyword in kw_list:
                if cancel_event and cancel_event.is_set():
                    break
                for pg in range(max_pages):
                    if cancel_event and cancel_event.is_set():
                        break
                    url = (
                        f"{BASE}/jobs?q={keyword.replace(' ', '+')}"
                        f"&l={location.replace(' ', '+')}&start={pg * 10}"
                    )
                    on_log(f"[Indeed] '{keyword}' — página {pg + 1}...")
                    try:
                        page.goto(url, wait_until="domcontentloaded", timeout=20000)
                        for _ in range(5):
                            if not _pagina_bloqueada(page):
                                break
                            page.wait_for_timeout(4000)

                        if _pagina_bloqueada(page):
                            on_log("[Indeed] Bloqueado pelo Cloudflare nesta busca.")
                            break

                        try:
                            page.wait_for_selector("div.job_seen_beacon, td.resultContent", timeout=10000)
                        except Exception:
                            pass

                        encontradas = _extrair_cards(page)
                        if not encontradas:
                            break
                        for vaga in encontradas:
                            if vaga["link"] not in links_vistos:
                                links_vistos.add(vaga["link"])
                                todas.append(vaga)
                    except Exception as exc:
                        on_log(f"[Indeed] Erro ('{keyword}', pág {pg + 1}): {exc}")
                        break

                    if not delay_humano(3.0, 6.0, cancel_event=cancel_event):
                        break

            browser.close()
    except Exception as exc:
        on_log(f"[Indeed] Erro ao iniciar navegador: {exc}")

    on_log(f"[Indeed] Concluído: {len(todas)} vagas únicas.")
    return todas
