# scrapers/vagas_com_br.py - Scraper do Vagas.com.br com Playwright
#
# O filtro de cidade do site é por PATH (/vagas-de-<termo>-em-<cidade>), não por
# querystring: o antigo "?c[]=florianopolis-sc" era inválido e a busca devolvia
# "Não encontramos resultados" sempre, o que fazia o scraper retornar 0 vagas.
from playwright.sync_api import sync_playwright
from utils.delays import delay_humano
from utils.modalidade import detectar_modalidade

# O site casa termos de forma frouxa, então vale variar a palavra-chave:
# "desenvolvedor" em Florianópolis pode vir vazio enquanto "programador" traz vagas.
KEYWORDS = ["desenvolvedor", "programador", "full-stack", "front-end", "back-end"]

BASE = "https://www.vagas.com.br"
TEXTO_SEM_RESULTADO = "Não encontramos resultados"

# O portal informa o nível da vaga; usar isso é mais confiável que inferir do título.
MAPA_NIVEL = {
    "júnior/trainee": "Júnior",
    "junior/trainee": "Júnior",
    "júnior": "Júnior",
    "junior": "Júnior",
    "pleno": "Pleno",
    "sênior": "Sênior",
    "senior": "Sênior",
    "estágio": "Estágio/Trainee",
    "estagio": "Estágio/Trainee",
    "trainee": "Estágio/Trainee",
}


def _normalizar_nivel(texto):
    """Traduz o rótulo de nível do portal para o vocabulário do main.py."""
    chave = (texto or "").strip().lower()
    return MAPA_NIVEL.get(chave)


def _extrair_cards(page, forcar_remota=False):
    vagas = []

    for card in page.query_selector_all("li.vaga"):
        titulo_el = card.query_selector("h2.cargo")
        if not titulo_el:
            continue

        link_el = card.query_selector("a.link-detalhes-vaga")
        empresa_el = card.query_selector("span.emprVaga")
        local_el = card.query_selector("div.vaga-local")
        nivel_el = card.query_selector("span.nivelVaga")

        href = (link_el.get_attribute("href") if link_el else "") or ""
        link = href if href.startswith("http") else BASE + href

        vaga = {
            "titulo": titulo_el.inner_text().strip(),
            "empresa": empresa_el.inner_text().strip() if empresa_el else "N/A",
            "localizacao": local_el.inner_text().strip() if local_el else "N/A",
            # A busca "-home-office" é nacional e o card nem sempre repete isso no
            # texto; sem forçar, a vaga cairia no padrão Presencial e seria tratada
            # como se fosse de Florianópolis pelo filtro de local.
            "modalidade": "Remota" if forcar_remota else detectar_modalidade(card.inner_text()),
            "data": "N/A",
            "link": link,
            "fonte": "Vagas.com.br",
        }

        # Só define "nivel" quando o portal informa; o main.py infere o resto pelo título
        nivel = _normalizar_nivel(nivel_el.inner_text() if nivel_el else "")
        if nivel:
            vaga["nivel"] = nivel

        vagas.append(vaga)

    return vagas


def _buscar(page, url, rotulo, max_pages, forcar_remota=False):
    vagas = []

    for pg in range(1, max_pages + 1):
        url_pagina = f"{url}?pg={pg}" if pg > 1 else url
        print(f"[Vagas.com.br] {rotulo} - página {pg}...")

        try:
            # "commit" em vez de "domcontentloaded": o site demora a liberar o evento
            # e o scraper antigo estourava timeout mesmo com a página respondendo 200.
            page.goto(url_pagina, wait_until="commit", timeout=25000)
            page.wait_for_timeout(4000)

            if TEXTO_SEM_RESULTADO in page.inner_text("body"):
                print(f"[Vagas.com.br] {rotulo}: sem resultados.")
                break

            encontradas = _extrair_cards(page, forcar_remota)
            if not encontradas:
                break

            vagas += encontradas

        except Exception as e:
            print(f"[Vagas.com.br] {rotulo} - erro na página {pg}: {e}")
            break

        delay_humano(3, 6)

    return vagas


def scrape_vagas_com_br(location="florianopolis", max_pages=2, incluir_home_office=True):
    """Raspa o Vagas.com.br: busca cada palavra-chave na cidade e, opcionalmente,
    as vagas home office (que valem de qualquer lugar)."""
    todas = []
    links_vistos = set()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                locale="pt-BR",
            )
            page = context.new_page()

            buscas = [
                (f"{BASE}/vagas-de-{kw}-em-{location}", f"'{kw}' em {location}", False)
                for kw in KEYWORDS
            ]
            if incluir_home_office:
                buscas += [
                    (f"{BASE}/vagas-de-{kw}-home-office", f"'{kw}' home office", True)
                    for kw in KEYWORDS
                ]

            for url, rotulo, forcar_remota in buscas:
                for vaga in _buscar(page, url, rotulo, max_pages, forcar_remota):
                    if vaga["link"] not in links_vistos:
                        links_vistos.add(vaga["link"])
                        todas.append(vaga)

            browser.close()

    except Exception as e:
        print(f"[Vagas.com.br] Erro ao iniciar navegador: {e}")

    print(f"[Vagas.com.br] ✅ {len(todas)} vagas únicas encontradas.")
    return todas
