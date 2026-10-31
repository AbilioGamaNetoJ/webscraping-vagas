# utils/modalidade.py - Detecção de modalidade (Remota / Híbrida / Presencial)
#
# Centralizado aqui porque os 4 scrapers precisam da mesma regra: quando a lógica
# estava copiada em cada um, "Trabalhe de Casa" (como o Catho escreve home office)
# não era reconhecido como remoto em nenhum deles.

TERMOS_REMOTO = [
    "remoto", "remote", "home office", "home-office", "homeoffice",
    "trabalhe de casa", "trabalho remoto", "trabalhe remoto",
    "100% remoto", "teletrabalho", "anywhere", "work from home",
]

TERMOS_HIBRIDO = [
    "híbrido", "hibrido", "hybrid", "híbrida", "hibrida", "semipresencial",
    "semi-presencial", "semi presencial",
]


def detectar_modalidade(texto):
    """Classifica a modalidade a partir de qualquer texto da vaga (card, badge, descrição).

    Presencial é o padrão quando nada indica remoto/híbrido — é o caso mais comum
    e o mais conservador, já que vaga presencial ainda passa pelo filtro de cidade."""
    texto_lower = (texto or "").lower()

    if any(termo in texto_lower for termo in TERMOS_REMOTO):
        return "Remota"

    if any(termo in texto_lower for termo in TERMOS_HIBRIDO):
        return "Híbrida"

    return "Presencial"
