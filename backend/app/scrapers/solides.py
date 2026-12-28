"""Sólides Vagas (vagas.solides.com.br) scraper using SSR Next.js RSC payload."""
from __future__ import annotations

import json
import re
import threading
import unicodedata
from typing import Callable
from urllib.parse import quote

import requests

from app.scrapers.filters import detectar_nivel
from app.scrapers.utils.delays import delay_humano
from app.scrapers.utils.headers import get_headers
from app.scrapers.utils.modalidade import detectar_modalidade

BASE_URL = "https://vagas.solides.com.br"
_RSC_CHUNK_RE = re.compile(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', re.DOTALL)


def _slugify(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii")
    norm = re.sub(r"[^a-zA-Z0-9]+", "-", norm.lower()).strip("-")
    return norm


def _location_slug(location: str) -> str:
    cleaned = (location or "").strip()
    if not cleaned:
        return "todas"
    parts = [p.strip() for p in cleaned.split(",") if p.strip()]
    if len(parts) >= 2 and len(parts[1]) == 2:
        return f"{_slugify(parts[0])}-{_slugify(parts[1])}"
    return _slugify(cleaned) or "todas"


def extract_rsc_text(html: str) -> str:
    """Decode Next.js App Router self.__next_f.push string chunks."""
    out: list[str] = []
    for raw in _RSC_CHUNK_RE.findall(html):
        try:
            out.append(json.loads('"' + raw + '"'))
        except Exception:
            continue
    return "".join(out)


def _extract_initial_data(html: str) -> dict | None:
    rsc = extract_rsc_text(html)
    marker = '"initialData":{'
    idx = rsc.find(marker)
    if idx == -1:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(rsc[idx + len('"initialData":') :])
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def _parse_modality(item: dict) -> str:
    if item.get("homeOffice") is True:
        return "Remota"
    job_type = str(item.get("jobType") or "").strip().lower()
    if "remoto" in job_type or "remote" in job_type or "home" in job_type:
        return "Remota"
    if "hibrid" in job_type or "híbrid" in job_type:
        return "Híbrida"
    if "presencial" in job_type:
        return "Presencial"
    return detectar_modalidade(item.get("title", ""), item.get("description", ""))


def _parse_level(item: dict) -> str:
    title_level = detectar_nivel(item.get("title", ""))
    if title_level != "Não especificado":
        return title_level
    seniorities = item.get("seniority")
    if isinstance(seniorities, list) and seniorities:
        names = [str(s.get("name", "")).lower() for s in seniorities if isinstance(s, dict)]
        joined = " ".join(names)
        if "estágio" in joined or "estagio" in joined or "trainee" in joined:
            return "Estágio/Trainee"
        if "junior" in joined or "júnior" in joined:
            return "Júnior"
        if "pleno" in joined:
            return "Pleno"
        if "sênior" in joined or "senior" in joined:
            return "Sênior"
    return "Não especificado"


def _parse_location(item: dict) -> str:
    city_obj = item.get("city")
    state_obj = item.get("state")
    city_name = city_obj.get("name", "").strip() if isinstance(city_obj, dict) else ""
    state_code = state_obj.get("code", "").strip() if isinstance(state_obj, dict) else ""
    if city_name and state_code:
        return f"{city_name}, {state_code}"
    if city_name:
        return city_name
    if state_code:
        return state_code
    return "N/A"


def scrape_solides(
    keywords: list[str],
    location: str = "Florianópolis, SC",
    max_pages: int = 2,
    on_log: Callable[[str], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> list[dict]:
    """Scrape public job listings from vagas.solides.com.br."""
    log = on_log or (lambda msg: None)
    vagas: list[dict] = []
    seen_ids: set[str] = set()

    loc_slug = _location_slug(location)
    scopes = [loc_slug] if loc_slug == "todas" else [loc_slug, "todas"]

    session = requests.Session()

    for scope in scopes:
        for keyword in keywords:
            if cancel_event and cancel_event.is_set():
                return vagas
            kw_encoded = quote(keyword.strip(), safe="")
            if not kw_encoded:
                continue

            for page in range(1, max_pages + 1):
                if cancel_event and cancel_event.is_set():
                    return vagas

                url = f"{BASE_URL}/vagas/{scope}/{kw_encoded}?page={page}"
                log(f"[Sólides] '{keyword}' ({scope}) — página {page}...")

                try:
                    resp = session.get(url, headers=get_headers(), timeout=18)
                    if resp.status_code != 200:
                        log(f"[Sólides] HTTP {resp.status_code} para '{keyword}' ({scope}).")
                        break

                    initial_data = _extract_initial_data(resp.text)
                    if not initial_data:
                        break

                    items = initial_data.get("data") or []
                    if not items:
                        break

                    added = 0
                    for item in items:
                        job_id = str(item.get("id") or "").strip()
                        title = str(item.get("title") or "").strip()
                        if not title:
                            continue
                        dedup_id = job_id or f"{title.lower()}|{str(item.get('companyName') or '').lower()}"
                        if dedup_id in seen_ids:
                            continue
                        seen_ids.add(dedup_id)

                        link = str(item.get("redirectLink") or "").strip()
                        if not link and job_id:
                            link = f"{BASE_URL}/vaga/{job_id}"

                        vagas.append(
                            {
                                "titulo": title,
                                "empresa": str(item.get("companyName") or "N/A").strip() or "N/A",
                                "localizacao": _parse_location(item),
                                "modalidade": _parse_modality(item),
                                "nivel": _parse_level(item),
                                "fonte": "Sólides",
                                "data": str(item.get("createdAt") or "N/A")[:10],
                                "link": link,
                            }
                        )
                        added += 1

                    total_pages = int(initial_data.get("totalPages") or 1)
                    if page >= total_pages or added == 0:
                        break

                except Exception as exc:
                    log(f"[Sólides] Erro na página {page} ({scope}): {exc}")
                    break

                delay_humano(0.8, 1.6, cancel_event=cancel_event)

    log(f"[Sólides] Concluído: {len(vagas)} vagas únicas.")
    return vagas
