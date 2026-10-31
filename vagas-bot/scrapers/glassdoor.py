# scrapers/glassdoor.py - Scraper do Glassdoor Brasil com Playwright
#
# O Glassdoor também está atrás do Cloudflare ("Um momento…"/"Somente humanos");
# com Chromium headless puro a página nunca libera. O playwright-stealth mascara
# os sinais de automação e o challenge passa.
#
# As classes do Glassdoor usam CSS modules com hash que muda a cada deploy
# (ex.: JobCard_jobTitle__4_O4L). Selecionar por prefixo estável da classe ou
# por data-test, nunca pelo nome completo com hash.
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
from utils.delays import delay_humano
from utils.modalidade import detectar_modalidade

# Textos (título ou corpo) que indicam challenge/bloqueio do Cloudflare
TEXTOS_BLOQUEIO = [
    "just a moment",
    "um momento",
    "attention required",
    "somente humanos",
    "access to this page has been denied",
    "solicitação bloqueada",
]


def _pagina_bloqueada(page):
    """Detecta se o Glassdoor devolveu challenge/bloqueio em vez de resultados."""
    titulo = page.title().lower()
    if any(t in titulo for t in TEXTOS_BLOQUEIO):
        return True
    return "bloqueou você" in page.inner_text("body").lower()


def scrape_glassdoor(keyword="desenvolvedor", location="Florianópolis", max_pages=3):
    """Raspa vagas do Glassdoor Brasil usando Playwright."""
    jobs = []

    try:
        with Stealth().use_sync(sync_playwright()) as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                locale="pt-BR"
            )
            page = context.new_page()

            for pg in range(1, max_pages + 1):
                url = (
                    f"https://www.glassdoor.com.br/Vaga/{keyword.replace(' ', '-')}-vagas-SRCH_KO0,{len(keyword)}.htm"
                    f"?locT=C&locId=2425124&p={pg}"  # locId de Florianópolis, SC
                )
                print(f"[Glassdoor] Página {pg} - Acessando...")

                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=20000)

                    # O challenge pode levar alguns segundos para liberar a página
                    for _ in range(6):
                        if not _pagina_bloqueada(page):
                            break
                        page.wait_for_timeout(5000)

                    if _pagina_bloqueada(page):
                        print("[Glassdoor] ⚠️ Bloqueado pelo Cloudflare. Interrompendo.")
                        break

                    # Os cards são hidratados por JS; esperar o primeiro aparecer
                    try:
                        page.wait_for_selector("li[data-test='jobListing']", timeout=10000)
                    except Exception:
                        pass

                    # Tenta múltiplos seletores (data-test é o mais estável)
                    cards = page.query_selector_all("li[data-test='jobListing']")
                    if not cards:
                        cards = page.query_selector_all("li[class*='JobsList_jobListItem']")
                    if not cards:
                        cards = page.query_selector_all("li.react-job-listing")

                    if not cards:
                        print(f"[Glassdoor] Nenhuma vaga na página {pg}.")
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
                            href = (titulo_el.get_attribute("href") or "")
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
