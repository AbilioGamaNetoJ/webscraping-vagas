"""LinkedIn job scraper using the public guest API."""
from __future__ import annotations

import threading
from typing import Callable

import requests
from bs4 import BeautifulSoup

from app.scrapers.utils.delays import delay_humano, exponential_backoff
from app.scrapers.utils.headers import get_headers
from app.scrapers.utils.modalidade import detectar_modalidade as detectar_modalidade_por_texto

MAX_TENTATIVAS = 3

DEFAULT_KEYWORDS = [
    "desenvolvedor full stack",
    "desenvolvedor frontend",
    "desenvolvedor backend",
]


def _detectar_modalidade(card) -> str:
    badge = card.find("span", class_="result-benefits__text")
    if not badge:
        badge = card.find("span", class_="job-search-card__workplace-type")
    if badge:
        badge_text = badge.get_text(strip=True).lower()
        if "presencial" in badge_text or "on-site" in badge_text:
            return "Presencial"
        return detectar_modalidade_por_texto(badge_text)
    return detectar_modalidade_por_texto(card.get_text(separator=" "))


def _buscar_keyword(
    keyword: str,
    location: str,
    max_pages: int,
    on_log: Callable[[str], None],
    cancel_event: threading.Event | None,
) -> list[dict]:
    jobs: list[dict] = []

    for page in range(max_pages):
        if cancel_event and cancel_event.is_set():
            break
        start = page * 25
        url = (
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
            f"?keywords={keyword.replace(' ', '+')}"
            f"&location={location.replace(' ', '+').replace(',', '%2C')}"
            f"&start={start}"
        )

        tentativa = 0
        while tentativa < MAX_TENTATIVAS:
            if cancel_event and cancel_event.is_set():
                break
            try:
                response = requests.get(url, headers=get_headers(), timeout=12)
                if response.status_code == 429:
                    on_log(f"[LinkedIn] 429 rate-limit em '{keyword}' (pág {page + 1}). Backoff...")
                    if not exponential_backoff(tentativa, cancel_event=cancel_event):
                        return jobs
                    tentativa += 1
                    continue

                soup = BeautifulSoup(response.text, "html.parser")
                cards = soup.find_all("li")
                if not cards:
                    break

                for card in cards:
                    title_tag = card.find("h3", class_="base-search-card__title")
                    company_tag = card.find("h4", class_="base-search-card__subtitle")
                    location_tag = card.find("span", class_="job-search-card__location")
                    date_tag = card.find("time")
                    link_tag = card.find("a", class_="base-card__full-link")

                    if title_tag:
                        jobs.append({
                            "titulo": title_tag.get_text(strip=True),
                            "empresa": company_tag.get_text(strip=True) if company_tag else "N/A",
                            "localizacao": location_tag.get_text(strip=True) if location_tag else "N/A",
                            "modalidade": _detectar_modalidade(card),
                            "data": date_tag.get("datetime", "N/A") if date_tag else "N/A",
                            "link": link_tag["href"] if link_tag and link_tag.has_attr("href") else "",
                            "fonte": "LinkedIn",
                        })
                break
            except Exception as exc:
                on_log(f"[LinkedIn] Erro em '{keyword}' pág {page + 1}: {exc}")
                break

        if not delay_humano(1.5, 3.5, cancel_event=cancel_event):
            break

    return jobs


def scrape_linkedin(
    keywords: list[str] | None = None,
    location: str = "Florianópolis, Santa Catarina, Brazil",
    max_pages: int = 2,
    on_log: Callable[[str], None] = print,
    cancel_event: threading.Event | None = None,
) -> list[dict]:
    todas_vagas: list[dict] = []
    links_vistos: set[str] = set()
    kw_list = [k.strip() for k in (keywords or DEFAULT_KEYWORDS) if k.strip()]

    for keyword in kw_list:
        if cancel_event and cancel_event.is_set():
            break
        on_log(f"[LinkedIn] Buscando '{keyword}' em {location}...")
        vagas = _buscar_keyword(keyword, location, max_pages, on_log, cancel_event)
        novas = 0
        for vaga in vagas:
            key = vaga["link"] or f"{vaga['titulo']}|{vaga['empresa']}"
            if key not in links_vistos:
                links_vistos.add(key)
                todas_vagas.append(vaga)
                novas += 1
        on_log(f"[LinkedIn] '{keyword}': {len(vagas)} encontradas ({novas} únicas).")
        if not delay_humano(2.0, 4.5, cancel_event=cancel_event):
            break

    on_log(f"[LinkedIn] Concluído: {len(todas_vagas)} vagas únicas.")
    return todas_vagas
