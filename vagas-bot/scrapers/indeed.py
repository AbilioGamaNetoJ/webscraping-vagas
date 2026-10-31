# scrapers/indeed.py - Scraper do Indeed Brasil com Playwright
#
# A paginação do Indeed é por offset de 10 resultados (&start=0, 10, 20...),
# não por número de página. O endpoint é o mesmo da busca normal do site.
#
# O Indeed está atrás do Cloudflare: com Chromium headless puro a busca volta
# como challenge ("Um momento…") ou bloqueio direto. O playwright-stealth
# mascara os sinais de automação e o challenge passa normalmente.
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
from utils.delays import delay_humano
from utils.modalidade import detectar_modalidade

BASE = "https://br.indeed.com"

# Mesma estratégia do LinkedIn: termos que cobrem as variações do perfil
# (full stack, front-end, back-end). Indeed é pesado, então poucas keywords.
KEYWORDS = [
    "desenvolvedor full stack",
    "desenvolvedor frontend",
    "desenvolvedor backend",
]

# Textos (título ou corpo) que indicam challenge/bloqueio do Cloudflare.
# O Indeed tem mensagens próprias além das padrões do Cloudflare.
TEXTOS_BLOQUEIO = [
    "just a moment",
    "um momento",
    "attention required",
    "access to this page has been denied",
    "solicitação bloqueada",
    "solicitacao bloqueada",
    "request blocked",
    "o sistema bloqueou você",
]


def _pagina_bloqueada(page):
    """Detecta se o Indeed devolveu challenge/bloqueio em vez de resultados."""
    titulo = page.title().lower()
    if any(t in titulo for t in TEXTOS_BLOQUEIO):
        return True
    return "bloqueou você" in page.inner_text("body").lower()


def _extrair_cards(page):
    """Extrai vagas da página atual, tentando seletores que o Indeed usa."""
    vagas = []

    # Indeed muda as classes com frequência (CSS modules com hash);
    # data-testid e job_seen_beacon são os mais estáveis.
    cards = page.query_selector_all("div.job_seen_beacon")
    if not cards:
        cards = page.query_selector_all("div[data-testid='slider_item']")
    if not cards:
        cards = page.query_selector_all("td.resultContent")

    for card in cards:
        # Versão atual do Indeed: h3.jobTitle > a.jcs-JobTitle > span (título).
        # Mantém variações antigas como fallback.
        titulo_el = card.query_selector("h3.jobTitle, h2.jobTitle")
        link_el = card.query_selector("a.jcs-JobTitle, h2.jobTitle a, h3.jobTitle a, a[data-testid='jobTitle']")
        empresa_el = card.query_selector("span[data-testid='company-name'], span.companyName")
        local_el = card.query_selector("div[data-testid='text-location'], div.companyLocation")
        data_el = card.query_selector("span[data-testid='myJobsStateDate'], span.date")

        if not titulo_el:
            continue

        href = (link_el.get_attribute("href") if link_el else "") or ""
        link = href if href.startswith("http") else BASE + href

        vagas.append({
            "titulo": titulo_el.inner_text().strip(),
            "empresa": empresa_el.inner_text().strip() if empresa_el else "N/A",
            "localizacao": local_el.inner_text().strip() if local_el else "N/A",
            # O badge "Remoto"/"Híbrido" do card entra no texto e é capturado
            # pela detecção centralizada
            "modalidade": detectar_modalidade(card.inner_text()),
            "data": data_el.inner_text().strip() if data_el else "N/A",
            "link": link,
            "fonte": "Indeed",
        })

    return vagas


def _buscar_keyword(page, keyword, location, max_pages):
    """Busca vagas de uma keyword específica, paginando por offset."""
    vagas = []

    for pg in range(max_pages):
        url = (
            f"{BASE}/jobs?"
            f"q={keyword.replace(' ', '+')}&l={location.replace(' ', '+')}"
            f"&start={pg * 10}"
        )
        print(f"[Indeed] '{keyword}' - página {pg + 1}...")

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=20000)

            # O challenge do Cloudflare pode levar alguns segundos para liberar
            # a página; espera até sair do "Um momento…" (máx. ~30s).
            for _ in range(6):
                if not _pagina_bloqueada(page):
                    break
                page.wait_for_timeout(5000)

            if _pagina_bloqueada(page):
                print("[Indeed] ⚠️ Bloqueado pelo Cloudflare. Interrompendo esta busca.")
                break

            # O título carrega antes dos cards, que são hidratados por JS;
            # esperar o card aparecer em vez de dormir um tempo fixo.
            try:
                page.wait_for_selector("div.job_seen_beacon, td.resultContent", timeout=10000)
            except Exception:
                pass

            encontradas = _extrair_cards(page)
            if not encontradas:
                print(f"[Indeed] '{keyword}': sem resultados na página {pg + 1}.")
                break

            vagas += encontradas

        except Exception as e:
            print(f"[Indeed] '{keyword}' - erro na página {pg + 1}: {e}")
            break

        delay_humano(4, 8)  # Indeed é rigoroso com ritmo de requisições

    return vagas


def scrape_indeed(location="Florianópolis, SC", max_pages=2):
    """Raspa o Indeed Brasil usando múltiplas palavras-chave, dedup por link."""
    todas = []
    links_vistos = set()

    try:
        with Stealth().use_sync(sync_playwright()) as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                locale="pt-BR",
            )
            page = context.new_page()

            for keyword in KEYWORDS:
                for vaga in _buscar_keyword(page, keyword, location, max_pages):
                    if vaga["link"] not in links_vistos:
                        links_vistos.add(vaga["link"])
                        todas.append(vaga)

                delay_humano(3, 7)  # Delay entre keywords

            browser.close()

    except Exception as e:
        print(f"[Indeed] Erro ao iniciar navegador: {e}")

    print(f"[Indeed] ✅ {len(todas)} vagas únicas encontradas.")
    return todas
