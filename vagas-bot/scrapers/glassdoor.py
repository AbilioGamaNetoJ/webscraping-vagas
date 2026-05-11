# scrapers/glassdoor.py - Scraper do Glassdoor Brasil com Playwright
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

def scrape_glassdoor(keyword="designer", location="São José", max_pages=3):
    """Raspa vagas do Glassdoor Brasil usando Playwright."""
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
                url = (
                    f"https://www.glassdoor.com.br/Vaga/{keyword.replace(' ', '-')}-vagas-SRCH_KO0,{len(keyword)}.htm"
                    f"?locT=C&locId=2407158&p={pg}"
                )
                print(f"[Glassdoor] Página {pg} - Acessando...")

                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=15000)
                    page.wait_for_timeout(3000)  # Glassdoor é mais lento

                    # Tenta múltiplos seletores
                    cards = page.query_selector_all("li.react-job-listing")
                    if not cards:
                        cards = page.query_selector_all("li[data-test='jobListing']")
                    if not cards:
                        cards = page.query_selector_all("li.JobsList_jobListItem__wjTHv")

                    if not cards:
                        print(f"[Glassdoor] Nenhuma vaga na página {pg}.")
                        break

                    for card in cards:
                        titulo_el = card.query_selector("a[data-test='job-link'], a.jobLink, a.JobCard_jobTitle__GLyJ1")
                        empresa_el = card.query_selector("span.EmployerProfile_compactEmployerName__9MGcV, div.jobHeader span")
                        local_el = card.query_selector("span[data-test='emp-location'], div.JobCard_location__N_iYE")
                        link_el = titulo_el  # O título geralmente é o link

                        if titulo_el:
                            texto_card = card.inner_text()
                            href = link_el.get_attribute("href") if link_el else ""
                            link = href if href.startswith("http") else "https://www.glassdoor.com.br" + href

                            jobs.append({
                                "titulo": titulo_el.inner_text().strip(),
                                "empresa": empresa_el.inner_text().strip() if empresa_el else "N/A",
                                "localizacao": local_el.inner_text().strip() if local_el else "N/A",
                                "modalidade": detectar_modalidade(texto_card),
                                "data": "N/A",
                                "link": link,
                                "fonte": "Glassdoor"
                            })

                except Exception as e:
                    print(f"[Glassdoor] Erro na página {pg}: {e}")
                    break

                delay_humano(3, 7)

            browser.close()

    except Exception as e:
        print(f"[Glassdoor] Erro ao iniciar navegador: {e}")

    print(f"[Glassdoor] ✅ {len(jobs)} vagas encontradas.")
    return jobs
