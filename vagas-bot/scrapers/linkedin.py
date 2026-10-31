# scrapers/linkedin.py - Scraper do LinkedIn (endpoint público guest API)
# Busca múltiplas palavras-chave para maximizar resultados
import requests
from bs4 import BeautifulSoup
from utils.headers import get_headers
from utils.delays import delay_humano, exponential_backoff
from utils.modalidade import detectar_modalidade as detectar_modalidade_por_texto

MAX_TENTATIVAS = 3

# Busca por termos que cobrem as variações de vaga do perfil (full stack, front-end, back-end)
KEYWORDS = [
    "desenvolvedor full stack",
    "desenvolvedor frontend",
    "desenvolvedor backend",
]

def detectar_modalidade(card):
    """Detecta a modalidade priorizando o badge do LinkedIn, que é mais confiável
    que o texto do card; sem badge, cai na detecção por texto compartilhada."""
    badge = card.find("span", class_="result-benefits__text")
    if not badge:
        badge = card.find("span", class_="job-search-card__workplace-type")
    if badge:
        badge_text = badge.get_text(strip=True).lower()
        if "presencial" in badge_text or "on-site" in badge_text:
            return "Presencial"
        return detectar_modalidade_por_texto(badge_text)

    return detectar_modalidade_por_texto(card.get_text(separator=" "))

def buscar_vagas_linkedin(keyword, location, max_pages=2):
    """Busca vagas de uma keyword específica no LinkedIn."""
    jobs = []

    for page in range(max_pages):
        start = page * 25
        url = (
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
            f"?keywords={keyword.replace(' ', '+')}"
            f"&location={location.replace(' ', '+').replace(',', '%2C')}"
            f"&start={start}"
        )

        tentativa = 0
        while tentativa < MAX_TENTATIVAS:
            try:
                response = requests.get(url, headers=get_headers(), timeout=10)

                if response.status_code == 429:
                    print(f"  ⚠️ Bloqueado (429). Backoff...")
                    exponential_backoff(tentativa)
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
                            "modalidade": detectar_modalidade(card),
                            "data": date_tag.get("datetime", "N/A") if date_tag else "N/A",
                            "link": link_tag["href"] if link_tag else "N/A",
                            "fonte": "LinkedIn"
                        })
                break

            except Exception as e:
                print(f"  Erro: {e}")
                break

        delay_humano(2, 5)

    return jobs

def scrape_linkedin(location="Florianópolis, Santa Catarina, Brazil", max_pages=2):
    """Busca vagas no LinkedIn usando múltiplas palavras-chave."""
    todas_vagas = []
    links_vistos = set()

    for keyword in KEYWORDS:
        print(f"[LinkedIn] 🔍 Buscando: '{keyword}'...")
        vagas = buscar_vagas_linkedin(keyword, location, max_pages)

        # Deduplica por link (mesma vaga pode aparecer em keywords diferentes)
        novas = 0
        for vaga in vagas:
            if vaga["link"] not in links_vistos:
                links_vistos.add(vaga["link"])
                todas_vagas.append(vaga)
                novas += 1

        print(f"[LinkedIn] '{keyword}': {len(vagas)} encontradas, {novas} novas")
        delay_humano(3, 7)  # Delay entre keywords

    print(f"[LinkedIn] ✅ Total: {len(todas_vagas)} vagas únicas encontradas.")
    return todas_vagas
