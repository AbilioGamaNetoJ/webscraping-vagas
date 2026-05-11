# main.py - Orquestrador principal + agendamento
import schedule
import time
import os
import pandas as pd
from scrapers.linkedin import scrape_linkedin
from scrapers.vagas_com_br import scrape_vagas_com_br
from scrapers.glassdoor import scrape_glassdoor
from scrapers.catho import scrape_catho

CSV_FILE = "vagas_designer_junior.csv"

# Palavras-chave que o TÍTULO da vaga deve conter (pelo menos uma)
TERMOS_RELEVANTES = [
    "designer", "design", "diagramador", "arte", "artista",
    "criativo", "criativa", "visual", "gráfico", "grafico",
    "ui", "ux", "web designer", "diretor de arte",
]

# Vagas com esses termos no título serão EXCLUÍDAS
TERMOS_EXCLUIDOS = [
    # Tech/Engenharia
    "data scientist", "data engineer", "scientist", "developer",
    "software engineer", "backend", "frontend developer", "full-stack",
    "devops", "machine learning", "product manager", "engineering lead",
    "architect", "analista de dados", "engenheiro", "reliability",
    "consultant", "mba", "supply chain", "billing",
    # Áreas de "design" que não são design gráfico
    "sobrancelhas", "unhas", "cílios", "cabelo", "moda",
    "interiores", "interior", "instrucional", "instructional",
    "nail", "hair", "fashion", "youtube manager",
]

def vaga_relevante(titulo):
    """Filtra vagas que são realmente da área de design."""
    titulo_lower = titulo.lower()

    # Primeiro exclui vagas claramente fora da área
    for termo in TERMOS_EXCLUIDOS:
        if termo in titulo_lower:
            return False

    # Depois verifica se contém algum termo relevante
    for termo in TERMOS_RELEVANTES:
        if termo in titulo_lower:
            return True

    return False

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

    # Filtra só vagas relevantes da área de design
    total_antes = len(todas_vagas)
    todas_vagas = [v for v in todas_vagas if vaga_relevante(v["titulo"])]
    descartadas = total_antes - len(todas_vagas)

    if descartadas > 0:
        print(f"[🔍] Filtro: {descartadas} vagas fora da área removidas.")

    print(f"[📊] {len(todas_vagas)} vagas relevantes de {total_antes} encontradas.")

    salvar_csv(todas_vagas)

# Executa agora e agenda para rodar a cada 1h30
executar_bot()
schedule.every(90).minutes.do(executar_bot)

print("\n⏳ Bot agendado. Próxima execução em 1h30...")
while True:
    schedule.run_pending()
    time.sleep(60)
