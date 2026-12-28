"""Shared work modality detection (Remota / Híbrida / Presencial)."""
from __future__ import annotations

TERMOS_REMOTO = [
    "remoto", "remote", "home office", "home-office", "homeoffice",
    "trabalhe de casa", "trabalho remoto", "trabalhe remoto",
    "100% remoto", "teletrabalho", "anywhere", "work from home",
]

TERMOS_HIBRIDO = [
    "híbrido", "hibrido", "hybrid", "híbrida", "hibrida", "semipresencial",
    "semi-presencial", "semi presencial",
]


def detectar_modalidade(texto: str | None) -> str:
    texto_lower = (texto or "").lower()
    if any(termo in texto_lower for termo in TERMOS_REMOTO):
        return "Remota"
    if any(termo in texto_lower for termo in TERMOS_HIBRIDO):
        return "Híbrida"
    return "Presencial"
