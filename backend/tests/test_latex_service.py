"""Tests for LaTeX escaping, ATS template rendering, and real Docker pdflatex compilation."""
from __future__ import annotations

import pytest

from app.schemas import (
    ResumeAINotes,
    ResumeContact,
    ResumeContent,
    ResumeEducationItem,
    ResumeExperienceItem,
    ResumeProjectItem,
    ResumeSkillGroup,
)
from app.services.latex_service import (
    check_latex_health,
    compile_tex_to_pdf,
    escape_latex,
    render_resume_latex,
)


def test_escape_latex_special_chars_and_accents():
    raw = "C# & Node.js 100% — R$ 500_00 {test} ~ ^ \\ Abílio Florianópolis São José ArtAço"
    escaped = escape_latex(raw)
    assert r"\#" in escaped
    assert r"\&" in escaped
    assert r"\%" in escaped
    assert r"\$" in escaped
    assert r"\_" in escaped
    assert "Abílio" in escaped
    assert "Florianópolis" in escaped
    assert "ArtAço" in escaped


@pytest.mark.asyncio
async def test_compile_ats_resume_in_docker_latex_service():
    ok, _ = await check_latex_health()
    if not ok:
        pytest.skip("LaTeX compiler Docker service not running")

    sample = ResumeContent(
        language="pt-BR",
        full_name="Abílio Gama Neto Junior",
        headline="Desenvolvedor Full Stack | JavaScript, TypeScript, React, Next.js, Node.js e PostgreSQL",
        contact=ResumeContact(
            location="Florianópolis, SC",
            phone="+55 48 98874-3897",
            email="abiliogamadev@gmail.com",
            linkedin_label="linkedin.com/in/abilio-gama",
            linkedin_url="https://www.linkedin.com/in/abilio-gama/",
            github_label="github.com/AbilioGamaNetoJ",
            github_url="https://github.com/AbilioGamaNetoJ",
            portfolio_label="abiliogama.dev/pt",
            portfolio_url="https://www.abiliogama.dev/pt/",
        ),
        summary=(
            "Desenvolvedor Full Stack com experiência prática em sites e sistemas web em produção "
            "para PMEs, utilizando React, Next.js, TypeScript, Node.js e PostgreSQL."
        ),
        experiences=[
            ResumeExperienceItem(
                role="Desenvolvedor Full Stack",
                company="Freelancer / Autônomo",
                location="Florianópolis, SC",
                period="Out. de 2023 até o momento",
                bullets=[
                    "Desenvolvi e publiquei sistemas web em produção com Next.js, React, TypeScript e PostgreSQL.",
                    "Conduzi o ciclo completo do requisito ao deploy com clientes de Florianópolis.",
                ],
            )
        ],
        production_projects=[
            ResumeProjectItem(
                name="ArtAço Sustentável",
                url_label="artacosustentavel.com.br",
                url="https://www.artacosustentavel.com.br/",
                description="Catálogo em Next.js 15, React 19, TypeScript, Directus CMS e Zustand.",
            ),
            ResumeProjectItem(
                name="Rede Prolar Móveis",
                url_label="redeprolarmoveis.com.br",
                url="https://redeprolarmoveis.com.br",
                description="Site e CMS em Cloudflare Workers com Clerk, Neon PostgreSQL, Drizzle e R2.",
            ),
        ],
        technical_projects=[
            ResumeProjectItem(
                name="Rei do Picadão | Sistema de Delivery",
                url_label="demo",
                url="https://restaurante-rei-picadao.vercel.app",
                repo_label="Repositório",
                repo_url="https://github.com/AbilioGamaNetoJ/restaurante-rei-picadao",
                subtitle="Projeto desenvolvido para restaurante em São José/SC.",
                bullets=[
                    "Plataforma com checkout PIX/cartão (Asaas), Clerk + RBAC e 64 testes unitários em Vitest.",
                    "Corrigi 133 apontamentos do SonarCloud mantendo nota A em segurança e confiabilidade.",
                ],
            )
        ],
        education=[
            ResumeEducationItem(
                degree="Análise e Desenvolvimento de Sistemas",
                institution="UniSENAI, Florianópolis, SC",
                period="Concluído em jun. de 2025",
            )
        ],
        skill_groups=[
            ResumeSkillGroup(category="Frontend", items=["TypeScript", "React", "Next.js", "Tailwind CSS"]),
            ResumeSkillGroup(category="Backend & Dados", items=["Node.js", "Python", "FastAPI", "PostgreSQL"]),
        ],
        ai_notes=ResumeAINotes(matched_keywords=["TypeScript", "React", "PostgreSQL"]),
    )

    tex = render_resume_latex(sample)
    result = await compile_tex_to_pdf(tex, "test_ats_resume.pdf", passes=2)

    assert result["page_count"] == 1
    assert result["ats_text_valid"] is True
    assert "Abílio Gama Neto Junior" in result["extracted_text"]
    assert "ArtAço Sustentável" in result["extracted_text"]
    assert "Florianópolis" in result["extracted_text"]
