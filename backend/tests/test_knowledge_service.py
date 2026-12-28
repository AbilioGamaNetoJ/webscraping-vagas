"""Tests for knowledge base parsing and extraction."""
from __future__ import annotations

from pathlib import Path
import uuid
from types import SimpleNamespace

from app.services.knowledge_service import (
    detect_job_language,
    detect_job_profile,
    extract_text_from_file,
    parse_answered_questionnaire,
    select_knowledge_docs_for_job,
)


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


def _fake_doc(slug: str, title: str, doc_type: str, is_active: bool = True):
    return SimpleNamespace(
        id=uuid.uuid4(),
        slug=slug,
        title=title,
        doc_type=doc_type,
        original_filename=None,
        content_text="sample",
        is_active=is_active,
    )


def test_select_knowledge_docs_for_dev_pt_job():
    docs = [
        _fake_doc("ai_rules", "Regras IA", "ai_rules", True),
        _fake_doc("curriculo_dev_pt", "Currículo Base PT", "resume_base_pt", True),
        _fake_doc("curriculo_dev_en", "Base Resume EN", "resume_base_en", True),
        _fake_doc("persona_base", "Persona", "persona_base", True),
        _fake_doc("curriculo_professor_pdf", "Currículo Professor", "resume_upload", False),
    ]
    res = select_knowledge_docs_for_job(
        docs,
        title="Desenvolvedor Full Stack TypeScript",
        description="Vaga remota com requisitos em React, Node.js, PostgreSQL e benefícios.",
        language="auto",
    )
    slugs = [d.slug for d in res["selected_docs"]]
    assert res["detected_profile"] == "dev"
    assert res["detected_language"] == "pt-BR"
    assert "curriculo_dev_pt" in slugs
    assert "curriculo_dev_en" not in slugs
    assert "curriculo_professor_pdf" not in slugs


def test_select_knowledge_docs_for_dev_en_job():
    docs = [
        _fake_doc("ai_rules", "Regras IA", "ai_rules", True),
        _fake_doc("curriculo_dev_pt", "Currículo Base PT", "resume_base_pt", True),
        _fake_doc("curriculo_dev_en", "Base Resume EN", "resume_base_en", True),
        _fake_doc("persona_base", "Persona", "persona_base", True),
        _fake_doc("curriculo_professor_pdf", "Currículo Professor", "resume_upload", False),
    ]
    res = select_knowledge_docs_for_job(
        docs,
        title="Full Stack Software Engineer",
        description="We are looking for a developer. Requirements: strong knowledge of TypeScript and React. Responsibilities and benefits included.",
        language="auto",
    )
    slugs = [d.slug for d in res["selected_docs"]]
    assert res["detected_profile"] == "dev"
    assert res["detected_language"] == "en"
    assert "curriculo_dev_en" in slugs
    assert "curriculo_dev_pt" not in slugs
    assert "curriculo_professor_pdf" not in slugs


def test_select_knowledge_docs_for_teaching_job():
    docs = [
        _fake_doc("ai_rules", "Regras IA", "ai_rules", True),
        _fake_doc("curriculo_dev_pt", "Currículo Base PT", "resume_base_pt", True),
        _fake_doc("curriculo_professor_pdf", "Currículo — Professor de Informática e Robótica", "resume_upload", False),
    ]
    res = select_knowledge_docs_for_job(
        docs,
        title="Professor de Informática e Robótica",
        description="Ministrar aulas de programação para ensino fundamental.",
        language="auto",
    )
    slugs = [d.slug for d in res["selected_docs"]]
    assert detect_job_profile("Professor de Informática", "") == "teaching"
    assert detect_job_language("Software Engineer", "Requirements and responsibilities", "pt-BR") == "pt-BR"
    assert res["detected_profile"] == "teaching"
    assert "curriculo_professor_pdf" in slugs
