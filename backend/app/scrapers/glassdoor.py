"""Glassdoor Brasil scraper using Playwright + Stealth."""
from __future__ import annotations

import threading
from typing import Callable

from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

from app.scrapers.utils.delays import delay_humano
from app.scrapers.utils.modalidade import detectar_modalidade

TEXTOS_BLOQUEIO = [
    "just a moment",
    "um momento",
    "attention required",
    "somente humanos",
    "access to this page has been denied",
    "solicitação bloqueada",
]


def _pagina_bloqueada(page) -> bool:
    titulo = page.title().lower()
    if any(t in titulo for t in TEXTOS_BLOQUEIO):
        return True
    return "bloqueou você" in page.inner_text("body").lower()


def scrape_glassdoor(
    keywords: list[str] | None = None,
    location: str = "Florianópolis",
    max_pages: int = 2,
    on_log: Callable[[str], None] = print,
    cancel_event: threading.Event | None = None,
) -> list[dict]:
    jobs: list[dict] = []
    keyword = (keywords[0] if keywords else "desenvolvedor").strip() or "desenvolvedor"

    try:
        with Stealth().use_sync(sync_playwright()) as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                locale="pt-BR",
            )
            page = context.new_page()

            for pg in range(1, max_pages + 1):
                if cancel_event and cancel_event.is_set():
                    break
                url = (
                    f"https://www.glassdoor.com.br/Vaga/{keyword.replace(' ', '-')}-vagas-SRCH_KO0,{len(keyword)}.htm"
                    f"?locT=C&locId=2425124&p={pg}"
                )
                on_log(f"[Glassdoor] Página {pg} ({keyword})...")
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=20000)
                    for _ in range(5):
                        if not _pagina_bloqueada(page):
                            break
                        page.wait_for_timeout(4000)

                    if _pagina_bloqueada(page):
                        on_log("[Glassdoor] Bloqueado pelo Cloudflare. Interrompendo fonte.")
                        break

                    try:
                        page.wait_for_selector("li[data-test='jobListing']", timeout=10000)
                    except Exception:
                        pass

                    cards = page.query_selector_all("li[data-test='jobListing']")
                    if not cards:
                        cards = page.query_selector_all("li[class*='JobsList_jobListItem']")
                    if not cards:
                        cards = page.query_selector_all("li.react-job-listing")
                    if not cards:
                        break

                    for card in cards:
                        titulo_el = card.query_selector(
                            "a[data-test='job-title'], a[class*='JobCard_jobTitle'], a.jobLink"
                        )
                        empresa_el = card.query_selector(
                            "span[class*='compactEmployerName'], div.jobHeader span"
                        )
                        local_el = card.query_selector(
                            "[data-test='emp-location'], div[class*='JobCard_location']"
                        )
                        if titulo_el:
                            texto_card = card.inner_text()
                            href = titulo_el.get_attribute("href") or ""
                            link = href if href.startswith("http") else "https://www.glassdoor.com.br" + href
                            jobs.append({
                                "titulo": titulo_el.inner_text().strip(),
                                "empresa": empresa_el.inner_text().strip() if empresa_el else "N/A",
                                "localizacao": local_el.inner_text().strip() if local_el else "N/A",
                                "modalidade": detectar_modalidade(texto_card),
                                "data": "N/A",
                                "link": link,
                                "fonte": "Glassdoor",
                            })
                except Exception as exc:
                    on_log(f"[Glassdoor] Erro na página {pg}: {exc}")
                    break
                if not delay_humano(2.5, 5.5, cancel_event=cancel_event):
                    break

            browser.close()
    except Exception as exc:
        on_log(f"[Glassdoor] Erro ao iniciar navegador: {exc}")

    on_log(f"[Glassdoor] Concluído: {len(jobs)} vagas encontradas.")
    return jobs
