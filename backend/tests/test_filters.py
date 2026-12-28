"""Tests for configurable scraper filters and deduplication."""
from __future__ import annotations

from app.schemas import ScrapeFilters
from app.scrapers.filters import apply_filters, build_dedup_key, detectar_nivel, vaga_relevante


def test_vaga_relevante_java_vs_javascript_and_scala():
    assert vaga_relevante("Desenvolvedor Full Stack JavaScript") is True
    assert vaga_relevante("Desenvolvedor Java Pleno") is False
    assert vaga_relevante("Engenheiro de Software — sistemas em escala") is True
    assert vaga_relevante("Desenvolvedor Scala Backend") is False
    assert vaga_relevante("Designer UI/UX Pleno") is False


def test_detectar_nivel():
    assert detectar_nivel("Desenvolvedor Full Stack Júnior") == "Júnior"
    assert detectar_nivel("Dev Frontend Pleno") == "Pleno"
    assert detectar_nivel("Engenheiro de Software Sênior") == "Sênior"
    assert detectar_nivel("Estágio em Desenvolvimento Web") == "Estágio/Trainee"
    assert detectar_nivel("Desenvolvedor Full Stack React/Node") == "Não especificado"


def test_apply_filters_location_and_levels():
    raw = [
        {
            "titulo": "Desenvolvedor Full Stack Júnior",
            "empresa": "Acme",
            "localizacao": "São Paulo, SP",
            "modalidade": "Remota",
            "fonte": "LinkedIn",
        },
        {
            "titulo": "Desenvolvedor Full Stack Pleno",
            "empresa": "LocalCo",
            "localizacao": "Coqueiros, Florianópolis, SC",
            "modalidade": "Presencial",
            "fonte": "LinkedIn",
        },
        {
            "titulo": "Desenvolvedor Full Stack Pleno",
            "empresa": "OtherCity",
            "localizacao": "Curitiba, PR",
            "modalidade": "Presencial",
            "fonte": "LinkedIn",
        },
        {
            "titulo": "Desenvolvedor Full Stack Sênior",
            "empresa": "SeniorCo",
            "localizacao": "Remoto",
            "modalidade": "Remota",
            "fonte": "LinkedIn",
        },
    ]
    kept, stats = apply_filters(raw, ScrapeFilters())
    assert len(kept) == 2
    assert {j["empresa"] for j in kept} == {"Acme", "LocalCo"}
    assert stats["discarded_level"] == 1
    assert stats["discarded_location"] == 1


def test_build_dedup_key_normalizes():
    assert build_dedup_key("  Dev Full Stack ", " ACME ") == "dev full stack|acme"
