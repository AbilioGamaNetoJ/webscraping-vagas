"""Tests for knowledge base parsing and extraction."""
from __future__ import annotations

from pathlib import Path

from app.services.knowledge_service import extract_text_from_file, parse_answered_questionnaire


def test_parse_answered_questionnaire_omits_blank_and_pular():
    sample = """
## 1. Motivação

**1.1 — Por que quer entrar numa equipe?**

R: Quero trabalhar com revisão de código e produto contínuo.

**1.2 — Pergunta em branco**

R:

**1.3 — Pergunta pulada**

R: pular
"""
    answered, total = parse_answered_questionnaire(sample)
    assert total == 3
    assert len(answered) == 1
    assert "revisão de código" in answered[0][1]


def test_extract_text_from_user_pdf_and_docx():
    repo_root = Path(__file__).resolve().parents[2]
    prof_pdf = repo_root / "curriculo_professor_abilio_gama.pdf"
    if prof_pdf.exists():
        txt = extract_text_from_file(prof_pdf)
        assert "Abílio Gama Neto Junior" in txt
        assert "Escola Expressão Viva" in txt

    digitro_docx = repo_root / "curriculo_abilio_gama_digitro.docx"
    if digitro_docx.exists():
        txt = extract_text_from_file(digitro_docx)
        assert "ArtAço Sustentável" in txt
        assert "Rede Prolar Móveis" in txt
