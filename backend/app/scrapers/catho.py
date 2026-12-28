"""Catho scraper using Playwright."""
from __future__ import annotations

import re
import threading
import unicodedata
from typing import Callable

from playwright.sync_api import sync_playwright

from app.scrapers.utils.delays import delay_humano
from app.scrapers.utils.modalidade import detectar_modalidade


def _slugify_location(location: str) -> str:
    nfkd = unicodedata.normalize("NFKD", location.strip().lower())
    ascii_text = "".join(c for c in nfkd if not unicodedata.combining(c))
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return slug or "florianopolis-sc"


def _extrair_localizacao(p_local) -> str:
    texto = " ".join(p_local.inner_text().split())
    if "-" in texto:
        return texto.split("-", 1)[1].strip()
    return texto.strip()


def scrape_catho(
    keywords: list[str] | None = None,
    location: str = "Florianópolis, SC",
    max_pages: int = 2,
    on_log: Callable[[str], None] = print,
    cancel_event: threading.Event | None = None,
) -> list[dict]:
    jobs: list[dict] = []
    links_vistos: set[str] = set()
    loc_slug = _slugify_location(location)
    kw_list = [k.strip() for k in (keywords or ["desenvolvedor"]) if k.strip()][:3]

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                locale="pt-BR",
            )
            page = context.new_page()

            for keyword in kw_list:
                if cancel_event and cancel_event.is_set():
                    break
                kw_slug = re.sub(r"[^a-z0-9]+", "-", keyword.lower()).strip("-")
                for pg in range(1, max_pages + 1):
                    if cancel_event and cancel_event.is_set():
                        break
                    url = f"https://www.catho.com.br/vagas/{kw_slug}/{loc_slug}/?page={pg}"
                    on_log(f"[Catho] '{keyword}' — página {pg}...")
                    try:
                        page.goto(url, wait_until="domcontentloaded", timeout=18000)
                        page.wait_for_timeout(2800)

                        cards = page.query_selector_all("article")
                        if not cards:
                            cards = page.query_selector_all(
                                "article[class*='job'], div[class*='JobCard'], a[data-testid='job-card']"
                            )
                        if not cards:
                            break

                        for card in cards:
                            titulo_el = card.query_selector("h2.title_offer a, h2, h3, a[class*='title']")
                            empresa_el = card.query_selector(
                                "span.text-12, p[class*='company'], span[data-testid='company-name']"
                            )
                            local_el = card.query_selector(
                                "p:has(span.i_job_location), p[class*='location'], span[data-testid='location']"
                            )
                            data_el = card.query_selector("span.tag")
                            if not titulo_el:
                                continue

                            texto_card = card.inner_text()
                            href = (
                                titulo_el.get_attribute("href")
                                if titulo_el.evaluate("el => el.tagName") == "A"
                                else ""
                            )
                            if not href:
                                link_el = card.query_selector("a")
                                href = (link_el.get_attribute("href") if link_el else "") or ""
                            link = href if href.startswith("http") else "https://www.catho.com.br" + href

                            if link in links_vistos:
                                continue
                            links_vistos.add(link)

                            data = "N/A"
                            if data_el and "publicada" in data_el.inner_text().lower():
                                data = data_el.inner_text().strip()

                            jobs.append({
                                "titulo": titulo_el.inner_text().strip(),
                                "empresa": empresa_el.inner_text().strip() if empresa_el else "N/A",
                                "localizacao": _extrair_localizacao(local_el) if local_el else "N/A",
                                "modalidade": detectar_modalidade(texto_card),
                                "data": data,
                                "link": link,
                                "fonte": "Catho",
                            })
                    except Exception as exc:
                        on_log(f"[Catho] Erro ('{keyword}', pág {pg}): {exc}")
                        break

                    if not delay_humano(2.5, 5.0, cancel_event=cancel_event):
                        break

            browser.close()
    except Exception as exc:
        on_log(f"[Catho] Erro ao iniciar navegador: {exc}")

    on_log(f"[Catho] Concluído: {len(jobs)} vagas únicas.")
    return jobs
