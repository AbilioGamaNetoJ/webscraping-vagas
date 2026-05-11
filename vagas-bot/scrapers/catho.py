# scrapers/catho.py - Scraper do Catho com Playwright
from playwright.sync_api import sync_playwright
from utils.delays import delay_humano

def detectar_modalidade(texto):
    """Detecta modalidade a partir do texto."""
    texto_lower = texto.lower()
    if "remoto" in texto_lower or "remote" in texto_lower or "home office" in texto_lower:
        return "Remota"
    elif "híbrido" in texto_lower or "hybrid" in texto_lower or "hibrido" in texto_lower:
        return "Híbrida"
    return "Presencial"

def scrape_catho(keyword="designer", location="sao-jose-sc", max_pages=3):
    """Raspa vagas do Catho usando Playwright."""
    jobs = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                locale="pt-BR"
            )
            page = context.new_page()

            for pg in range(1, max_pages + 1):
                url = f"https://www.catho.com.br/vagas/{keyword.replace(' ', '-')}/{location}/?page={pg}"
                print(f"[Catho] Página {pg} - Acessando...")

                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=15000)
                    page.wait_for_timeout(3000)  # Espera JS carregar

                    # Tenta múltiplos seletores (Catho muda com frequência)
                    cards = page.query_selector_all("article[class*='job'], div[class*='JobCard'], a[data-testid='job-card']")
                    if not cards:
                        cards = page.query_selector_all("article, div[class*='card']")
                        # Filtra só cards que parecem vagas
                        cards = [c for c in cards if c.query_selector("h2, h3")]

                    if not cards:
                        print(f"[Catho] Nenhuma vaga na página {pg}.")
                        break

                    for card in cards:
                        titulo_el = card.query_selector("h2, h3, a[class*='title']")
                        empresa_el = card.query_selector("p[class*='company'], span[data-testid='company-name']")
                        local_el = card.query_selector("p[class*='location'], span[data-testid='location']")
                        link_el = card.query_selector("a")

                        if titulo_el:
                            texto_card = card.inner_text()
                            href = ""
                            if link_el:
                                href = link_el.get_attribute("href") or ""
                            elif card.evaluate("el => el.tagName") == "A":
                                href = card.get_attribute("href") or ""
                            link = href if href.startswith("http") else "https://www.catho.com.br" + href

                            jobs.append({
                                "titulo": titulo_el.inner_text().strip(),
                                "empresa": empresa_el.inner_text().strip() if empresa_el else "N/A",
                                "localizacao": local_el.inner_text().strip() if local_el else "N/A",
                                "modalidade": detectar_modalidade(texto_card),
                                "data": "N/A",
                                "link": link,
                                "fonte": "Catho"
                            })

                except Exception as e:
                    print(f"[Catho] Erro na página {pg}: {e}")
                    break

                delay_humano(3, 7)

            browser.close()

    except Exception as e:
        print(f"[Catho] Erro ao iniciar navegador: {e}")

    print(f"[Catho] ✅ {len(jobs)} vagas encontradas.")
    return jobs
