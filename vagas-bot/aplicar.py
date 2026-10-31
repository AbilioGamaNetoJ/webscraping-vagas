# aplicar.py - Assistente semi-automático de candidatura
#
# NÃO processa vagas do LinkedIn: o LinkedIn proíbe candidaturas automatizadas
# nos seus termos de uso e o risco é banimento da conta. Use "python main.py"
# para encontrar vagas e "python aplicar.py" (este script) só para as demais
# fontes (Catho, Vagas.com.br, Glassdoor).
#
# O script nunca clica em "enviar"/"confirmar"/"finalizar cadastro". Ele abre
# a vaga, mostra pontos do currículo pra destacar, tenta preencher campos de
# contato e anexar o PDF do currículo quando encontra um formulário de
# candidatura real, e sempre para pra você revisar e concluir manualmente.
import csv
import os
import re
from datetime import datetime

from playwright.sync_api import sync_playwright

import ia

VAGAS_CSV = "vagas_dev_fullstack.csv"
CANDIDATURAS_CSV = "candidaturas.csv"
SESSOES_DIR = ".sessoes"  # perfis de navegador persistentes (login salvo por fonte)
CARTAS_DIR = "cartas"  # textos gerados pela IA, um arquivo por vaga
MAX_PERGUNTAS_ABERTAS = 5  # limite de chamadas à IA por vaga

# Ajuste este caminho se o currículo em PDF for movido de lugar
CURRICULO_PDF = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..",
    "CURRICULO_LINKEDIN", "Criacao_Curriculo", "curriculo_abilio_gama.pdf",
)

# Dados de contato (fonte: CURRICULO_LINKEDIN/Criacao_Curriculo/curriculo_abilio_gama.md)
NOME_COMPLETO = "Abílio Gama Neto Junior"
EMAIL_CONTATO = "abiliogamadev@gmail.com"
TELEFONE_CONTATO = "48988743897"

# Fontes em que o script pode atuar. O LinkedIn fica de fora de propósito.
FONTES_PERMITIDAS = {"Catho", "Vagas.com.br", "Glassdoor"}

TERMOS_BOTAO_CANDIDATURA = [
    "candidatar", "candidate-se", "aplicar", "inscrever",
    "tenho interesse",  # Vagas.com.br usa "TENHO INTERESSE NESSA VAGA"
    "enviar candidatura", "enviar currículo", "apply now", "apply",
]

TERMOS_PAGINA_CADASTRO = [
    "cadastro-candidato", "criar sua senha", "criar conta", "crie sua conta",
    "crie sua senha", "fazer login", "entrar na sua conta", "/login",
]

# Palavras encontradas no texto da vaga -> ponto do currículo pra destacar.
PONTOS_DESTAQUE = {
    "react native": "Conhecimentos introdutórios em React Native com Expo",
    "react": "React 19 em produção (ArtAço Sustentável, Sabor Ilhéu, Nando Studio, PatriciaH Back, Rei do Picadão)",
    "next.js": "Next.js 15/16 em produção em múltiplos sites publicados",
    "nextjs": "Next.js 15/16 em produção em múltiplos sites publicados",
    "astro": "Astro usado em sites em produção (também é a stack dos portfólios próprios)",
    "node": "Node.js com APIs REST e PostgreSQL (Neon + Drizzle) no Rei do Picadão",
    "typescript": "TypeScript em todos os projetos em produção e projetos técnicos",
    "postgres": "PostgreSQL com Neon/Drizzle e Supabase (Rei do Picadão, Dashboard Administrativo)",
    "vitest": "Testes automatizados com Vitest (64 testes unitários no Rei do Picadão)",
    "playwright": "Testes E2E de segurança com Playwright (Rei do Picadão)",
    "teste automatizado": "Testes automatizados com Vitest e Playwright em produção",
    "seo": "SEO local e dados estruturados em JSON-LD (Sabor Ilhéu, Nando Studio, PatriciaH Back)",
    "tailwind": "Tailwind CSS e shadcn/ui (Nando Studio Barbearia)",
    "autenticaç": "Autenticação com Clerk e RBAC (Rei do Picadão)",
    "rbac": "Controle de acesso baseado em perfis - RBAC (Rei do Picadão, Dashboard Administrativo)",
    "sonar": "Correção de 133 apontamentos do SonarCloud (20 vulnerabilidades, 5 bugs), mantendo nota A",
    "freelanc": "Freelancer Full Stack desde out/2025: ciclo completo do requisito ao deploy, contato direto com clientes",
    "cms": "Implantação do CMS Directus em VPS (ArtAço Sustentável)",
    "i18n": "Internacionalização (i18n) pt/es (Nando Studio Barbearia)",
    "whatsapp": "Integrações via WhatsApp para pedidos/agendamentos em produção",
}


def carregar_vagas():
    """Lê o CSV gerado pelo main.py com as vagas encontradas."""
    if not os.path.exists(VAGAS_CSV):
        return []
    with open(VAGAS_CSV, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def carregar_ja_processadas():
    """Lê quais vagas (por link) já foram tratadas em execuções anteriores."""
    if not os.path.exists(CANDIDATURAS_CSV):
        return set()
    with open(CANDIDATURAS_CSV, newline="", encoding="utf-8-sig") as f:
        return {row["link"] for row in csv.DictReader(f)}


def registrar_status(vaga, status):
    """Grava o resultado da candidatura para não reprocessar a vaga depois."""
    existe = os.path.exists(CANDIDATURAS_CSV)
    with open(CANDIDATURAS_CSV, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["titulo", "empresa", "link", "fonte", "status", "data"])
        if not existe:
            writer.writeheader()
        writer.writerow({
            "titulo": vaga["titulo"],
            "empresa": vaga["empresa"],
            "link": vaga["link"],
            "fonte": vaga["fonte"],
            "status": status,
            "data": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })


def pontos_de_destaque(texto_pagina):
    """Cruza o texto da vaga com pontos do currículo para exibir como sugestão."""
    texto = texto_pagina.lower()
    return [ponto for chave, ponto in PONTOS_DESTAQUE.items() if chave in texto]


def parece_pagina_de_cadastro_ou_login(url, texto_pagina):
    """Heurística pra evitar preencher/prosseguir num muro de login ou criação de conta."""
    alvo = f"{url.lower()} {texto_pagina.lower()[:1500]}"
    return any(termo in alvo for termo in TERMOS_PAGINA_CADASTRO)


def clicar_botao_candidatura(page):
    """Procura e clica no botão inicial de candidatura, se existir.
    Nunca avança além do primeiro clique (sem encadear outras etapas)."""
    for termo in TERMOS_BOTAO_CANDIDATURA:
        for role in ("button", "link"):
            try:
                elemento = page.get_by_role(role, name=termo, exact=False).first
                if elemento.is_visible():
                    elemento.click()
                    return True
            except Exception:
                continue
    return False


def preencher_contato_se_vazio(page):
    """Preenchimento best-effort de nome/e-mail/telefone e upload do currículo.
    Só mexe em campos visíveis e vazios; nunca em senha, checkbox ou radio."""
    preenchido = []

    campos = [
        (["nome", "name"], NOME_COMPLETO),
        (["email", "e-mail"], EMAIL_CONTATO),
        (["telefone", "celular", "phone", "fone"], TELEFONE_CONTATO),
    ]

    try:
        inputs = page.query_selector_all(
            "input:not([type=hidden]):not([type=password])"
            ":not([type=checkbox]):not([type=radio]):not([type=submit])"
        )
    except Exception:
        inputs = []

    for el in inputs:
        try:
            if not el.is_visible() or (el.input_value() or "").strip():
                continue
            atributos = " ".join(filter(None, [
                el.get_attribute("name"), el.get_attribute("id"),
                el.get_attribute("placeholder"), el.get_attribute("aria-label"),
            ])).lower()
            for chaves, valor in campos:
                if any(chave in atributos for chave in chaves):
                    el.fill(valor)
                    preenchido.append(valor)
                    break
        except Exception:
            continue

    try:
        arquivos = page.query_selector_all("input[type=file]")
        if arquivos and os.path.exists(CURRICULO_PDF):
            arquivos[0].set_input_files(CURRICULO_PDF)
            preenchido.append("currículo (PDF)")
    except Exception:
        pass

    return preenchido


def _slug(texto):
    limpo = re.sub(r"[^a-z0-9]+", "-", texto.lower())
    return limpo.strip("-")[:60]


def salvar_carta(vaga, conteudo):
    """Salva o texto gerado num arquivo, pra você poder revisar/reaproveitar depois."""
    os.makedirs(CARTAS_DIR, exist_ok=True)
    caminho = os.path.join(CARTAS_DIR, f"{_slug(vaga['empresa'])}-{_slug(vaga['titulo'])}.md")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(f"# {vaga['titulo']} — {vaga['empresa']}\n\n{vaga['link']}\n\n---\n\n{conteudo}\n")
    return caminho


def perguntas_abertas_da_pagina(page):
    """Encontra textareas visíveis e tenta descobrir a pergunta associada a cada uma."""
    encontradas = []
    try:
        areas = page.query_selector_all("textarea")
    except Exception:
        return encontradas

    for area in areas:
        try:
            if not area.is_visible() or (area.input_value() or "").strip():
                continue
            rotulo = ""
            id_area = area.get_attribute("id")
            if id_area:
                label = page.query_selector(f'label[for="{id_area}"]')
                if label:
                    rotulo = label.inner_text().strip()
            if not rotulo:
                rotulo = (area.get_attribute("placeholder")
                          or area.get_attribute("aria-label")
                          or area.get_attribute("name") or "").strip()
            if rotulo:
                encontradas.append((rotulo, area))
        except Exception:
            continue

    return encontradas[:MAX_PERGUNTAS_ABERTAS]


def gerar_textos_com_ia(vaga, descricao, page):
    """Gera o pitch da vaga e respostas para perguntas abertas do formulário."""
    blocos = []

    print("[IA] Gerando texto de candidatura com a GLM-5.3 Flash...")
    try:
        pitch = ia.gerar_pitch(vaga["titulo"], vaga["empresa"], descricao)
    except Exception as e:
        print(f"[IA] Falhou ao gerar o texto: {e}")
        return blocos

    print(f"\n{'=' * 60}\nTEXTO SUGERIDO:\n{'=' * 60}\n{pitch}\n{'=' * 60}")
    if ia.tem_lacuna(pitch):
        print("[!] O texto tem marcador [PREENCHER: ...] — a IA não inventou o que falta.")
        print("    Preencha o questionário em persona/questionario.md pra reduzir isso.")
    blocos.append(("Mensagem de candidatura", pitch))

    for pergunta, area in perguntas_abertas_da_pagina(page):
        print(f"\n[IA] Respondendo pergunta do formulário: \"{pergunta[:70]}\"")
        try:
            resposta = ia.responder_pergunta(pergunta, vaga["titulo"], descricao)
        except Exception as e:
            print(f"[IA] Falhou: {e}")
            continue
        print(f"\n--- Resposta sugerida ---\n{resposta}\n---")
        blocos.append((pergunta, resposta))
        escolha = input("Colar essa resposta no campo? [s/N]: ").strip().lower()
        if escolha == "s":
            try:
                area.fill(resposta)
                print("[i] Colado. Revise antes de enviar.")
            except Exception as e:
                print(f"[!] Não consegui colar: {e}")

    return blocos


def processar_vaga(context, vaga):
    print(f"\n{'-' * 60}")
    print(f"[{vaga['fonte']}] {vaga['titulo']} — {vaga['empresa']}")
    print(vaga["link"])

    page = context.new_page()
    try:
        page.goto(vaga["link"], wait_until="domcontentloaded", timeout=20000)
        page.wait_for_timeout(2000)
    except Exception as e:
        print(f"[!] Não consegui abrir a vaga: {e}")
        registrar_status(vaga, "erro_ao_abrir")
        page.close()
        return

    descricao = page.inner_text("body")

    # Sem chave de API configurada, cai no modo estático (palavras-chave do currículo)
    if not ia.ia_disponivel():
        pontos = pontos_de_destaque(descricao)
        if pontos:
            print("Pontos do currículo pra destacar nessa vaga:")
            for p in pontos:
                print(f"  - {p}")

    clicar_botao_candidatura(page)
    page.wait_for_timeout(2000)

    if parece_pagina_de_cadastro_ou_login(page.url, page.inner_text("body")):
        print("[!] Essa vaga exige login/cadastro na plataforma.")
        print("    Faça login manualmente nesta aba — a sessão fica salva")
        print("    e as próximas vagas dessa fonte já abrirão logadas.")
    else:
        preenchido = preencher_contato_se_vazio(page)
        if preenchido:
            print(f"[i] Preenchi automaticamente: {', '.join(preenchido)}")

        if ia.ia_disponivel():
            blocos = gerar_textos_com_ia(vaga, descricao, page)
            if blocos:
                conteudo = "\n\n".join(f"## {titulo}\n\n{texto}" for titulo, texto in blocos)
                print(f"[i] Textos salvos em: {salvar_carta(vaga, conteudo)}")

        print("[i] Revise os campos e finalize a candidatura manualmente na aba aberta.")

    resposta = input("\nStatus desta vaga — [s] enviada / [p] pular / Enter = deixar pendente: ").strip().lower()
    page.close()

    if resposta == "s":
        registrar_status(vaga, "enviada")
    elif resposta == "p":
        registrar_status(vaga, "pulada")
    else:
        print("[~] Deixada pendente — vai aparecer de novo na próxima execução.")


def main():
    vagas = carregar_vagas()
    if not vagas:
        print(f"Nenhuma vaga encontrada em '{VAGAS_CSV}'. Rode 'python main.py' primeiro.")
        return

    if ia.ia_disponivel():
        _, respondidas, total = ia.contexto_persona()
        print(f"[IA] {ia.MODELO} ativo · questionário: {respondidas}/{total} respondidas")
        if respondidas == 0:
            print("[IA] Questionário em branco: os textos virão só com a base factual e")
            print("     vão trazer marcadores [PREENCHER: ...] onde faltar informação pessoal.")
    else:
        print("[IA] ZAI_API_KEY não configurada no .env — usando o modo estático")
        print("     (pontos do currículo por palavra-chave, sem texto gerado).")

    ignoradas_linkedin = sum(1 for v in vagas if v["fonte"] == "LinkedIn")
    if ignoradas_linkedin:
        print(f"[i] {ignoradas_linkedin} vaga(s) do LinkedIn ignorada(s) de propósito (risco de banimento).")

    ja_processadas = carregar_ja_processadas()
    pendentes = [
        v for v in vagas
        if v["fonte"] in FONTES_PERMITIDAS and v["link"] not in ja_processadas
    ]

    if not pendentes:
        print("Nenhuma vaga pendente para candidatura.")
        return

    print(f"[i] {len(pendentes)} vaga(s) pendente(s) para candidatura.")

    por_fonte = {}
    for v in pendentes:
        por_fonte.setdefault(v["fonte"], []).append(v)

    with sync_playwright() as p:
        for fonte, lista in por_fonte.items():
            perfil = os.path.join(SESSOES_DIR, fonte.lower().replace(".", "").replace(" ", "_"))
            print(f"\n=== {fonte}: {len(lista)} vaga(s) ===")
            context = p.chromium.launch_persistent_context(perfil, headless=False)
            for vaga in lista:
                processar_vaga(context, vaga)
            context.close()

    print("\n[✓] Fim da sessão de candidaturas.")


if __name__ == "__main__":
    main()
