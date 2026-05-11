# scrapers/vagas_com_br.py - Scraper do Vagas.com.br com Playwright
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

def scrape_vagas_com_br(keyword="designer", location="sao-jose-sc", max_pages=3):
    """Raspa vagas do Vagas.com.br usando Playwright."""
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
                url = f"https://www.vagas.com.br/vagas-de-{keyword.replace(' ', '-')}?c%5B%5D={location}&pg={pg}"
                print(f"[Vagas.com.br] Página {pg} - Acessando...")

                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=15000)
                    page.wait_for_timeout(2000)  # Espera JS carregar

                    cards = page.query_selector_all("li.vaga, div.vaga, section.grupoDeVagas")

                    if not cards:
                        print(f"[Vagas.com.br] Nenhuma vaga na página {pg}.")
                        break

                    for card in cards:
                        titulo_el = card.query_selector("h2.cargo, a.link-detalhes-vaga")
                        empresa_el = card.query_selector("span.emprVaga, span.empresa")
                        local_el = card.query_selector("span.local, span.vaga-local")
                        link_el = card.query_selector("a.link-detalhes-vaga, a")

                        if titulo_el:
                            texto_card = card.inner_text()
                            href = link_el.get_attribute("href") if link_el else ""
                            link = href if href.startswith("http") else "https://www.vagas.com.br" + href

                            jobs.append({
                                "titulo": titulo_el.inner_text().strip(),
                                "empresa": empresa_el.inner_text().strip() if empresa_el else "N/A",
                                "localizacao": local_el.inner_text().strip() if local_el else "N/A",
                                "modalidade": detectar_modalidade(texto_card),
                                "data": "N/A",
                                "link": link,
                                "fonte": "Vagas.com.br"
                            })

                except Exception as e:
                    print(f"[Vagas.com.br] Erro na página {pg}: {e}")
                    break

                delay_humano(3, 7)

            browser.close()

    except Exception as e:
        print(f"[Vagas.com.br] Erro ao iniciar navegador: {e}")

    print(f"[Vagas.com.br] ✅ {len(jobs)} vagas encontradas.")
    return jobs
