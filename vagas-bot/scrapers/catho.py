# scrapers/catho.py - Scraper do Catho com Playwright
from playwright.sync_api import sync_playwright
from utils.delays import delay_humano
from utils.modalidade import detectar_modalidade

def _extrair_localizacao(p_local):
    """O parágrafo de localização vem como '1 vaga - Florianópolis'
    (com <strong> no meio); retorna só o que vem depois do primeiro '-'."""
    texto = " ".join(p_local.inner_text().split())
    if "-" in texto:
        return texto.split("-", 1)[1].strip()
    return texto.strip()

def scrape_catho(keyword="desenvolvedor", location="florianopolis-sc", max_pages=3):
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

                    # Cada vaga é um <article>; mantém variações antigas como fallback
                    cards = page.query_selector_all("article")
                    if not cards:
                        cards = page.query_selector_all("article[class*='job'], div[class*='JobCard'], a[data-testid='job-card']")
                    if not cards:
                        cards = page.query_selector_all("div[class*='card']")
                        # Filtra só cards que parecem vagas
                        cards = [c for c in cards if c.query_selector("h2, h3")]

                    if not cards:
                        print(f"[Catho] Nenhuma vaga na página {pg}.")
                        break

                    for card in cards:
                        titulo_el = card.query_selector("h2.title_offer a, h2, h3, a[class*='title']")
                        empresa_el = card.query_selector("span.text-12, p[class*='company'], span[data-testid='company-name']")
                        local_el = card.query_selector("p:has(span.i_job_location), p[class*='location'], span[data-testid='location']")
                        data_el = card.query_selector("span.tag")

                        if titulo_el:
                            texto_card = card.inner_text()
                            href = titulo_el.get_attribute("href") if titulo_el.evaluate("el => el.tagName") == "A" else ""
                            if not href:
                                link_el = card.query_selector("a")
                                href = (link_el.get_attribute("href") if link_el else "") or ""
                            link = href if href.startswith("http") else "https://www.catho.com.br" + href

                            # A data vem como tag "Publicada Ontem"/"Publicada Hoje";
                            # ignorar outras tags como "Recrutador ativo"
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
