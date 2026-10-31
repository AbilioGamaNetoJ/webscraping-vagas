# main.py - Orquestrador principal + agendamento
import schedule
import time
import os
import re
import pandas as pd
from scrapers.linkedin import scrape_linkedin
from scrapers.vagas_com_br import scrape_vagas_com_br
from scrapers.glassdoor import scrape_glassdoor
from scrapers.catho import scrape_catho
from scrapers.indeed import scrape_indeed

CSV_FILE = "vagas_dev_fullstack.csv"

# Palavras-chave que o TÍTULO da vaga deve conter (pelo menos uma)
# Alinhadas ao currículo: dev Full Stack JS/TS (React, Next.js, Node.js, PostgreSQL)
TERMOS_RELEVANTES = [
    "desenvolvedor", "desenvolvedora", "developer", "programador", "programadora",
    "full stack", "fullstack", "full-stack",
    "frontend", "front-end", "front end",
    "backend", "back-end", "back end",
    "engenheiro de software", "engenheira de software", "software engineer",
    "web developer", "webdev",
    "react", "next.js", "nextjs", "node.js", "nodejs",
    "javascript", "typescript",
]

# Vagas com esses termos no título serão EXCLUÍDAS
TERMOS_EXCLUIDOS = [
    # Stacks/tecnologias fora do perfil do currículo (JS/TS, React, Next.js, Node.js)
    # ("java" e "scala" são tratados à parte em vaga_relevante: "java" casaria
    #  dentro de "javascript" e "scala" casaria dentro de "escala")
    "j2ee", ".net", "dotnet", "c#", "c++", "php", "ruby", "golang",
    # Outros frameworks de frontend: o perfil é React/Next.js
    "angular", "vue", "svelte", "ember", "backbone", "jquery",
    # Plataformas/CMS e nichos que apareceram nas buscas reais
    "joomla", "etl", "power bi", "powerbuilder", "jogos", "games", "game dev",
    "salesforce", "sap", "abap", "mainframe", "cobol", "delphi", "rpg",
    "android", "ios", "swift", "kotlin", "objective-c", "flutter", "unity",
    "wordpress", "drupal", "magento", "sharepoint",
    # Áreas técnicas não alinhadas ao perfil (infra, dados, QA, gestão)
    "devops", "sre", "site reliability", "dba", "sysadmin",
    "infraestrutura", "administrador de redes", "suporte técnico", "helpdesk",
    "data scientist", "data engineer", "engenheiro de dados", "cientista de dados",
    "analista de dados", "business intelligence", "machine learning",
    "qa", "quality assurance", "tester", "teste manual",
    "product manager", "product owner", "scrum master", "project manager",
    # Design (fora do escopo de desenvolvimento web)
    "designer", "design gráfico", "ui/ux", "ux/ui",
    # Outras áreas sem relação
    "vendas", "comercial", "financeiro", "contábil", "recursos humanos",
]

def vaga_relevante(titulo):
    """Filtra vagas que são realmente da área de desenvolvimento web (full stack / frontend / backend)."""
    titulo_lower = titulo.lower()

    # "java" isolado (não "javascript") indica stack fora do perfil
    if "java" in titulo_lower and "javascript" not in titulo_lower:
        return False

    # "scala" como palavra inteira: evita casar dentro de "escala"
    if re.search(r"\bscala\b", titulo_lower):
        return False

    # Primeiro exclui vagas claramente fora da área
    for termo in TERMOS_EXCLUIDOS:
        if termo in titulo_lower:
            return False

    # Depois verifica se contém algum termo relevante
    for termo in TERMOS_RELEVANTES:
        if termo in titulo_lower:
            return True

    return False

# Níveis aceitos para candidatura (Estágio/Trainee e Sênior+ ficam de fora)
NIVEIS_ACEITOS = {"Júnior", "Pleno", "Não especificado"}

TERMOS_ESTAGIO = ["estágio", "estagio", "estagiário", "estagiaria", "trainee"]

TERMOS_SENIOR = [
    "sênior", "senior", " sr ", " sr.", "(sr)", "especialista", "specialist",
    "staff", "principal", "tech lead", "líder técnico", "lider tecnico",
    "arquiteto", "architect", "coordenador", "gerente", "manager", "head of",
]

TERMOS_PLENO = ["pleno", "mid-level", "mid level", " pl "]

TERMOS_JUNIOR = ["júnior", "junior", " jr ", " jr.", "(jr)"]

def detectar_nivel(titulo):
    """Detecta o nível da vaga a partir do título: Júnior, Pleno, Sênior, Estágio/Trainee
    ou Não especificado (quando o título não indica nível algum)."""
    # Espaços nas pontas ajudam a casar abreviações isoladas como " jr " ou " sr "
    titulo_lower = f" {titulo.lower()} "

    if any(termo in titulo_lower for termo in TERMOS_ESTAGIO):
        return "Estágio/Trainee"

    if any(termo in titulo_lower for termo in TERMOS_SENIOR):
        return "Sênior"

    if any(termo in titulo_lower for termo in TERMOS_PLENO):
        return "Pleno"

    if any(termo in titulo_lower for termo in TERMOS_JUNIOR):
        return "Júnior"

    return "Não especificado"

# Vaga que exige presença física (Presencial ou Híbrida) só serve se for em
# Florianópolis. Vaga Remota é aceita de qualquer localização.
# Necessário porque os portais ignoram o filtro de cidade da busca e devolvem
# vaga presencial de São Paulo, Salvador, Manaus etc.
MODALIDADES_QUE_EXIGEM_PRESENCA = {"Presencial", "Híbrida"}

# Basta conter a cidade: bairros do Continente (Estreito, Coqueiros, Capoeiras...)
# são Florianópolis e chegam como "Coqueiros, Florianópolis, SC".
# Não incluir nome de bairro solto aqui: "Centro", "Estreito" e "Canto" existem
# em outras cidades e gerariam falso positivo.
TERMOS_FLORIANOPOLIS = ["florianópolis", "florianopolis", "floripa"]

# Fontes cuja BUSCA já é restrita a Florianópolis pela própria URL
# (Catho: /florianopolis-sc/ · Vagas.com.br: ?c[]=florianopolis-sc · Glassdoor: locId
#  · Indeed: parâmetro l= da querystring).
# Nessas, localização vazia significa "o scraper não extraiu o campo", não
# "vaga de outra cidade" — descartar por isso jogaria fora vaga boa.
# O LinkedIn fica fora de propósito: seu parâmetro de localização é ignorado
# pelo endpoint, então lá a cidade precisa estar explícita na vaga.
FONTES_COM_BUSCA_RESTRITA_A_FLORIPA = {"Catho", "Vagas.com.br", "Glassdoor", "Indeed"}

LOCALIZACAO_AUSENTE = ("", "n/a", "não informado", "nao informado")

def localizacao_compativel(localizacao, modalidade, fonte=""):
    """Aceita vaga remota de qualquer lugar; presencial/híbrida só em Florianópolis.

    Quando a localização não vem preenchida, confia na fonte: se a busca daquele
    portal já era restrita a Florianópolis, aceita; se não era (LinkedIn), descarta."""
    if modalidade not in MODALIDADES_QUE_EXIGEM_PRESENCA:
        return True

    local_lower = (localizacao or "").strip().lower()

    if local_lower in LOCALIZACAO_AUSENTE:
        return fonte in FONTES_COM_BUSCA_RESTRITA_A_FLORIPA

    return any(termo in local_lower for termo in TERMOS_FLORIANOPOLIS)

def salvar_csv(jobs):
    """Salva novas vagas no CSV sem duplicar (chave: título + empresa)."""
    existentes = set()

    if os.path.exists(CSV_FILE):
        df_existente = pd.read_csv(CSV_FILE)
        # Chave de deduplicação: título + empresa (normalizado)
        for _, row in df_existente.iterrows():
            chave = f"{str(row.get('titulo', '')).strip().lower()}|{str(row.get('empresa', '')).strip().lower()}"
            existentes.add(chave)

    novas = []
    for j in jobs:
        chave = f"{j['titulo'].strip().lower()}|{j['empresa'].strip().lower()}"
        if chave not in existentes:
            existentes.add(chave)  # Evita duplicatas dentro da mesma execução
            novas.append(j)

    if novas:
        df_novas = pd.DataFrame(novas)
        df_novas.to_csv(CSV_FILE, mode="a", header=not os.path.exists(CSV_FILE), index=False)
        print(f"\n[✓] {len(novas)} nova(s) vaga(s) salva(s).")
    else:
        print("\n[~] Nenhuma vaga nova encontrada.")

def executar_bot():
    print(f"\n{'='*50}")
    print("--- Iniciando busca de vagas ---")
    print(f"{'='*50}\n")

    todas_vagas = []

    # LinkedIn (requests - sempre funciona)
    todas_vagas += scrape_linkedin()

    # Sites com Playwright (precisam de JavaScript)
    todas_vagas += scrape_vagas_com_br()
    todas_vagas += scrape_glassdoor()
    todas_vagas += scrape_catho()
    todas_vagas += scrape_indeed()

    # Filtra só vagas relevantes de desenvolvimento web (full stack / frontend / backend)
    total_antes = len(todas_vagas)
    todas_vagas = [v for v in todas_vagas if vaga_relevante(v["titulo"])]
    descartadas_area = total_antes - len(todas_vagas)

    # Marca o nível de cada vaga e mantém só Júnior, Pleno e as que não indicam nível
    # (Estágio/Trainee e Sênior+ são descartadas). Fonte que já informa o nível
    # (ex.: Vagas.com.br) tem prioridade — é mais confiável que inferir do título.
    for v in todas_vagas:
        if not v.get("nivel"):
            v["nivel"] = detectar_nivel(v["titulo"])

    total_pos_area = len(todas_vagas)
    todas_vagas = [v for v in todas_vagas if v["nivel"] in NIVEIS_ACEITOS]
    descartadas_nivel = total_pos_area - len(todas_vagas)

    # Presencial/híbrida só em Florianópolis; remota de qualquer lugar
    total_pos_nivel = len(todas_vagas)
    todas_vagas = [
        v for v in todas_vagas
        if localizacao_compativel(v["localizacao"], v["modalidade"], v["fonte"])
    ]
    descartadas_local = total_pos_nivel - len(todas_vagas)

    if descartadas_area > 0:
        print(f"[🔍] Filtro de área: {descartadas_area} vagas fora da área removidas.")
    if descartadas_nivel > 0:
        print(f"[🔍] Filtro de nível: {descartadas_nivel} vagas Sênior/Estágio removidas.")
    if descartadas_local > 0:
        print(f"[🔍] Filtro de local: {descartadas_local} vagas presenciais/híbridas fora de Florianópolis removidas.")

    print(f"[📊] {len(todas_vagas)} vagas relevantes de {total_antes} encontradas.")

    if todas_vagas:
        junior = sum(1 for v in todas_vagas if v["nivel"] == "Júnior")
        pleno = sum(1 for v in todas_vagas if v["nivel"] == "Pleno")
        sem_nivel = sum(1 for v in todas_vagas if v["nivel"] == "Não especificado")
        print(f"[📈] Júnior: {junior} · Pleno: {pleno} · Não especificado: {sem_nivel}")

        remotas = sum(1 for v in todas_vagas if v["modalidade"] == "Remota")
        presenciais = sum(1 for v in todas_vagas if v["modalidade"] == "Presencial")
        hibridas = sum(1 for v in todas_vagas if v["modalidade"] == "Híbrida")
        print(f"[📍] Remota: {remotas} · Presencial (Floripa): {presenciais} · Híbrida (Floripa): {hibridas}")

    salvar_csv(todas_vagas)

# Executa agora e agenda para rodar a cada 1h30
executar_bot()
schedule.every(90).minutes.do(executar_bot)

print("\n⏳ Bot agendado. Próxima execução em 1h30...")
while True:
    schedule.run_pending()
    time.sleep(60)
