"""On-demand full job description extractor with graceful fallback."""
from __future__ import annotations

import re

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

from app.scrapers.solides import extract_rsc_text
from app.scrapers.utils.headers import get_headers

BLOCK_MARKERS = (
    "just a moment",
    "um momento",
    "somente humanos",
    "access denied",
    "solicitação bloqueada",
    "bloqueou você",
    "verificação adicional necessária",
    "additional verification required",
    "ray id",
    "cloudflare",
    "enable javascript and cookies",
    "checking your browser",
    "fazer login",
    "entrar na sua conta",
)

BODY_BLOCK_MARKERS = BLOCK_MARKERS[:-2]


def _clean_text(text: str) -> str:
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()]
    cleaned = [ln for ln in lines if ln]
    return "\n".join(cleaned)[:16000]


def _fetch_linkedin_description(url: str) -> tuple[bool, str, str]:
    """Use LinkedIn's public guest jobPosting endpoint when job ID is in URL."""
    match = re.search(r"(?:/view/[^/?#]*-|currentJobId=|/jobs/view/)(\d+)", url)
    if not match:
        match = re.search(r"(\d{8,12})", url)

    target_url = (
        f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{match.group(1)}"
        if match
        else url
    )

    try:
        resp = requests.get(target_url, headers=get_headers(), timeout=15)
        if resp.status_code != 200:
            return False, "", f"LinkedIn retornou HTTP {resp.status_code}."
        soup = BeautifulSoup(resp.text, "html.parser")
        desc = (
            soup.find("div", class_="show-more-less-html__markup")
            or soup.find("div", class_="description__text")
            or soup.find("section", class_="description")
        )
        if not desc:
            return False, "", "Não foi possível localizar o bloco de descrição no LinkedIn."
        text = _clean_text(desc.get_text(separator="\n"))
        if len(text) < 60:
            return False, "", "Descrição extraída do LinkedIn veio curta ou vazia."
        return True, text, "Descrição extraída via LinkedIn."
    except Exception as exc:
        return False, "", f"Erro ao consultar LinkedIn: {exc}"


def _fetch_with_playwright(url: str, source: str) -> tuple[bool, str, str]:
    selectors = {
        "Vagas.com.br": [
            "div.job-description__text",
            "div.texto",
            "section.job-description",
            "main",
        ],
        "Catho": [
            "div[class*='JobDescription']",
            "section[class*='description']",
            "article",
            "main",
        ],
        "Indeed": [
            "div#jobDescriptionText",
            "div.jobsearch-JobComponent-description",
            "main",
        ],
        "Glassdoor": [
            "div[class*='JobDetails_jobDescription']",
            "div.desc",
            "main",
        ],
    }

    try:
        with Stealth().use_sync(sync_playwright()) as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                locale="pt-BR",
            )
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=22000)
            page.wait_for_timeout(3000)

            title_low = page.title().lower()
            body_text = page.inner_text("body")
            body_low = body_text.lower()[:1200]
            if any(m in title_low for m in BLOCK_MARKERS) or any(m in body_low for m in BODY_BLOCK_MARKERS):
                browser.close()
                return (
                    False,
                    "",
                    "O portal bloqueou a leitura automática (Cloudflare/verificação humana). Abra a vaga no navegador e cole a descrição manualmente abaixo.",
                )

            for sel in selectors.get(source, ["main", "article", "body"]):
                el = page.query_selector(sel)
                if el:
                    txt = _clean_text(el.inner_text())
                    if len(txt) >= 120:
                        browser.close()
                        return True, txt, f"Descrição extraída automaticamente de {source}."

            txt = _clean_text(body_text)
            browser.close()
            if len(txt) >= 120:
                return True, txt, f"Texto principal extraído de {source}."
            return False, "", "Página carregada sem descrição legível. Cole manualmente abaixo."
    except Exception as exc:
        return False, "", f"Não foi possível extrair automaticamente ({exc}). Cole a descrição manualmente."


def _fetch_solides_description(url: str) -> tuple[bool, str, str]:
    """Extract full job description directly from Sólides SSR payload (no browser needed)."""
    import json

    try:
        resp = requests.get(url, headers=get_headers(), timeout=15)
        if resp.status_code != 200:
            return False, "", f"Sólides retornou HTTP {resp.status_code}."

        rsc = extract_rsc_text(resp.text)
        marker = '"description":"'
        idx = rsc.find(marker)
        while idx != -1:
            try:
                raw_desc, _ = json.JSONDecoder().raw_decode(rsc[idx + len('"description":') :])
                if isinstance(raw_desc, str) and not raw_desc.startswith("$") and len(raw_desc) >= 60:
                    soup = BeautifulSoup(raw_desc, "html.parser")
                    text = _clean_text(soup.get_text(separator="\n"))
                    if len(text) >= 60:
                        return True, text, "Descrição extraída automaticamente da Sólides."
            except Exception:
                pass
            idx = rsc.find(marker, idx + len(marker))

        soup = BeautifulSoup(resp.text, "html.parser")
        main = soup.find("main") or soup.find("article")
        if main:
            text = _clean_text(main.get_text(separator="\n"))
            if len(text) >= 120:
                return True, text, "Descrição extraída automaticamente da Sólides."
        return False, "", "Não foi possível localizar a descrição na página da Sólides."
    except Exception as exc:
        return False, "", f"Erro ao consultar Sólides: {exc}"


def fetch_job_description(url: str, source: str = "") -> tuple[bool, str, str]:
    """Return (success, extracted_text, message)."""
    if not url or not url.startswith("http"):
        return False, "", "Vaga sem link válido. Cole a descrição manualmente."
    if source == "LinkedIn" or "linkedin.com" in url.lower():
        return _fetch_linkedin_description(url)
    if source == "Sólides" or "solides.com.br" in url.lower():
        return _fetch_solides_description(url)
    return _fetch_with_playwright(url, source)
