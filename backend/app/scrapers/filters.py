"""Configurable job relevance, level, modality, location, and deduplication rules."""
from __future__ import annotations

import re

from app.schemas import ScrapeFilters

DEFAULT_TERMOS_RELEVANTES = [
    "desenvolvedor", "desenvolvedora", "developer", "programador", "programadora",
    "full stack", "fullstack", "full-stack",
    "frontend", "front-end", "front end",
    "backend", "back-end", "back end",
    "engenheiro de software", "engenheira de software", "software engineer",
    "web developer", "webdev",
    "react", "next.js", "nextjs", "node.js", "nodejs",
    "javascript", "typescript",
]

DEFAULT_TERMOS_EXCLUIDOS = [
    "j2ee", ".net", "dotnet", "c#", "c++", "php", "ruby", "golang",
    "angular", "vue", "svelte", "ember", "backbone", "jquery",
    "joomla", "etl", "power bi", "powerbuilder", "jogos", "games", "game dev",
    "salesforce", "sap", "abap", "mainframe", "cobol", "delphi", "rpg",
    "android", "ios", "swift", "kotlin", "objective-c", "flutter", "unity",
    "wordpress", "drupal", "magento", "sharepoint",
    "devops", "sre", "site reliability", "dba", "sysadmin",
    "infraestrutura", "administrador de redes", "suporte técnico", "helpdesk",
    "data scientist", "data engineer", "engenheiro de dados", "cientista de dados",
    "analista de dados", "business intelligence", "machine learning",
    "qa", "quality assurance", "tester", "teste manual",
    "product manager", "product owner", "scrum master", "project manager",
    "designer", "design gráfico", "ui/ux", "ux/ui",
    "vendas", "comercial", "financeiro", "contábil", "recursos humanos",
]

TERMOS_ESTAGIO = ["estágio", "estagio", "estagiário", "estagiaria", "trainee"]

TERMOS_SENIOR = [
    "sênior", "senior", " sr ", " sr.", "(sr)", "especialista", "specialist",
    "staff", "principal", "tech lead", "líder técnico", "lider tecnico",
    "arquiteto", "architect", "coordenador", "gerente", "manager", "head of",
]

TERMOS_PLENO = ["pleno", "mid-level", "mid level", " pl "]

TERMOS_JUNIOR = ["júnior", "junior", " jr ", " jr.", "(jr)"]

MODALIDADES_QUE_EXIGEM_PRESENCA = {"Presencial", "Híbrida"}
FONTES_COM_BUSCA_RESTRITA_A_LOCAL = {"Catho", "Vagas.com.br", "Glassdoor", "Indeed"}
LOCALIZACAO_AUSENTE = ("", "n/a", "não informado", "nao informado")


def default_filters_dict() -> dict:
    return ScrapeFilters(
        relevant_terms=list(DEFAULT_TERMOS_RELEVANTES),
        excluded_terms=list(DEFAULT_TERMOS_EXCLUIDOS),
    ).model_dump()


def build_dedup_key(title: str, company: str) -> str:
    return f"{(title or '').strip().lower()}|{(company or '').strip().lower()}"[:512]


def detectar_nivel(titulo: str) -> str:
    titulo_lower = f" {(titulo or '').lower()} "
    if any(t in titulo_lower for t in TERMOS_ESTAGIO):
        return "Estágio/Trainee"
    if any(t in titulo_lower for t in TERMOS_SENIOR):
        return "Sênior"
    if any(t in titulo_lower for t in TERMOS_PLENO):
        return "Pleno"
    if any(t in titulo_lower for t in TERMOS_JUNIOR):
        return "Júnior"
    return "Não especificado"


def vaga_relevante(
    titulo: str,
    relevant_terms: list[str] | None = None,
    excluded_terms: list[str] | None = None,
) -> bool:
    titulo_lower = (titulo or "").lower()
    rel = [t.strip().lower() for t in (relevant_terms or DEFAULT_TERMOS_RELEVANTES) if t.strip()]
    exc = [t.strip().lower() for t in (excluded_terms or DEFAULT_TERMOS_EXCLUIDOS) if t.strip()]

    # Handle "java" vs "javascript" and whole-word "scala"
    if "java" in titulo_lower and "javascript" not in titulo_lower:
        if "java" not in rel:
            return False
    if re.search(r"\bscala\b", titulo_lower) and "scala" not in rel:
        return False

    for termo in exc:
        if termo in titulo_lower:
            return False

    if not rel:
        return True

    return any(termo in titulo_lower for termo in rel)


def localizacao_compativel(
    localizacao: str,
    modalidade: str,
    fonte: str = "",
    location_terms: list[str] | None = None,
    restrict_onsite: bool = True,
) -> bool:
    if not restrict_onsite or modalidade not in MODALIDADES_QUE_EXIGEM_PRESENCA:
        return True

    local_lower = (localizacao or "").strip().lower()
    if local_lower in LOCALIZACAO_AUSENTE:
        return fonte in FONTES_COM_BUSCA_RESTRITA_A_LOCAL

    terms = [t.strip().lower() for t in (location_terms or ["florianópolis", "florianopolis", "floripa"]) if t.strip()]
    if not terms:
        return True
    return any(termo in local_lower for termo in terms)


def apply_filters(jobs: list[dict], filters: ScrapeFilters) -> tuple[list[dict], dict[str, int]]:
    """Run relevance, level, modality, and location filters. Returns (kept_jobs, stats)."""
    stats = {
        "total_raw": len(jobs),
        "discarded_area": 0,
        "discarded_level": 0,
        "discarded_modality": 0,
        "discarded_location": 0,
    }

    current = list(jobs)

    if filters.apply_relevance_filter:
        rel_terms = filters.relevant_terms or DEFAULT_TERMOS_RELEVANTES
        exc_terms = filters.excluded_terms or DEFAULT_TERMOS_EXCLUIDOS
        kept = [v for v in current if vaga_relevante(v.get("titulo", ""), rel_terms, exc_terms)]
        stats["discarded_area"] = len(current) - len(kept)
        current = kept

    for v in current:
        if not v.get("nivel"):
            v["nivel"] = detectar_nivel(v.get("titulo", ""))

    if filters.accepted_levels:
        accepted_levels = set(filters.accepted_levels)
        kept = [v for v in current if v.get("nivel") in accepted_levels]
        stats["discarded_level"] = len(current) - len(kept)
        current = kept

    if filters.accepted_modalities:
        accepted_mods = set(filters.accepted_modalities)
        kept = [v for v in current if v.get("modalidade") in accepted_mods]
        stats["discarded_modality"] = len(current) - len(kept)
        current = kept

    kept = [
        v
        for v in current
        if localizacao_compativel(
            v.get("localizacao", ""),
            v.get("modalidade", "Presencial"),
            v.get("fonte", ""),
            location_terms=filters.location_terms,
            restrict_onsite=filters.restrict_onsite_to_location,
        )
    ]
    stats["discarded_location"] = len(current) - len(kept)
    return kept, stats
