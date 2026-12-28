"""Tailored ATS LaTeX resume generation, iterative feedback revision, and manual recompilation."""
from __future__ import annotations

import json
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import GeneratedResume, Job
from app.schemas import ResumeContent
from app.services.ai_providers.router import resolve_provider
from app.services.knowledge_service import build_ai_context_for_job
from app.services.latex_service import compile_tex_to_pdf, render_resume_latex


def _language_instruction(language: str) -> str:
    if language == "en":
        return "Escreva TODO o currículo em INGLÊS (language='en')."
    if language == "pt-BR":
        return "Escreva TODO o currículo em PORTUGUÊS DO BRASIL (language='pt-BR')."
    return (
        "Detecte o idioma da vaga: se a descrição estiver predominantemente em inglês, "
        "escreva o currículo inteiro em inglês (language='en'); caso contrário, em português do Brasil (language='pt-BR')."
    )


def _build_resume_system_prompt(ai_context: dict) -> str:
    profile_note = (
        "\n- NOTA DE PERFIL: Esta vaga foi identificada como de docência/educação. "
        "Neste caso, destaque a experiência como Professor de Informática, Programação e Robótica como eixo principal.\n"
        if ai_context.get("detected_profile") == "teaching"
        else ""
    )
    return (
        "Você é um especialista sênior em recrutamento técnico e otimização ATS (Applicant Tracking System) "
        "que prepara currículos em formato estruturado para compilação em LaTeX de 1 página A4.\n\n"
        f"{ai_context['rules']}\n\n"
        "DIRETRIZES DE OTIMIZAÇÃO ATS E CONCISÃO (OBRIGATÓRIO: 1 ÚNICA PÁGINA A4):\n"
        "- Incorpore naturalmente as palavras-chave técnicas literais da vaga que EXISTEM na base de conhecimento do candidato.\n"
        "- Ordene habilidades e projetos colocando primeiro o que mais conversa com a vaga.\n"
        "- O currículo DEVE caber confortavelmente em EXATAMENTE 1 PÁGINA A4: resumo de 2 a 3 linhas, no máximo 2 a 3 bullets curtos por experiência, 3 projetos em produção mais aderentes à vaga (descrição de 1 a 2 linhas cada) e 1 projeto técnico enxuto.\n"
        "- Use verbos de ação concretos + tecnologia + entrega/resultado comprovado.\n"
        "- Preencha ai_notes.matched_keywords com as palavras-chave da vaga atendidas, "
        "ai_notes.missing_requirements com requisitos da vaga que o candidato não possui (sem inventar no currículo), "
        f"e ai_notes.tailoring_summary com um resumo curto das adaptações feitas.{profile_note}\n\n"
        f"# BASE DE CONHECIMENTO SELECIONADA PARA ESTA VAGA\n\n{ai_context['context']}"
    )


def _next_version(db: Session, job_id: uuid.UUID) -> int:
    current = db.execute(
        select(func.max(GeneratedResume.version)).where(GeneratedResume.job_id == job_id)
    ).scalar()
    return (current or 0) + 1


async def generate_resume_for_job(
    db: Session,
    job: Job,
    provider_id: str | None = None,
    model: str | None = None,
    language: str = "auto",
    user_instructions: str = "",
    parent_resume: GeneratedResume | None = None,
    knowledge_doc_ids: list[uuid.UUID] | None = None,
) -> GeneratedResume:
    ai_context = build_ai_context_for_job(
        db,
        job=job,
        language=language,
        doc_ids=knowledge_doc_ids,
    )
    provider, resolved_model, resolved_effort = resolve_provider(db, provider_id, model)

    system_prompt = _build_resume_system_prompt(ai_context)
    job_desc = (job.description or "").strip() or "(Descrição completa não informada; adapte usando título, empresa, nível e modalidade.)"

    if parent_resume is not None:
        user_prompt = (
            f"TAREFA: REFAZER E CORRIGIR CURRÍCULO ATS (revisão da versão v{parent_resume.version}).\n\n"
            f"VAGA ALVO:\n"
            f"- Título: {job.title}\n"
            f"- Empresa: {job.company}\n"
            f"- Localização: {job.location} | Modalidade: {job.modality} | Nível: {job.level}\n"
            f"- Descrição da vaga:\n---\n{job_desc[:9000]}\n---\n\n"
            f"VERSÃO ANTERIOR (v{parent_resume.version}, gerou {parent_resume.page_count} página(s)):\n"
            f"```json\n{json.dumps(parent_resume.content_json, ensure_ascii=False)}\n```\n\n"
            f"PROBLEMA RELATADO / INSTRUÇÕES DE CORREÇÃO DO CANDIDATO (PRIORIDADE MÁXIMA):\n"
            f"{user_instructions}\n\n"
            f"{_language_instruction(language)}\n"
            "Corrija exatamente os pontos pedidos mantendo 100% de fidelidade factual à Base de Conhecimento."
        )
    else:
        extra = f"\nINSTRUÇÕES ADICIONAIS DO CANDIDATO:\n{user_instructions}\n" if user_instructions.strip() else ""
        user_prompt = (
            f"TAREFA: GERAR CURRÍCULO PERSONALIZADO OTIMIZADO PARA ATS (1 PÁGINA A4 EM LATEX).\n\n"
            f"VAGA ALVO:\n"
            f"- Título: {job.title}\n"
            f"- Empresa: {job.company}\n"
            f"- Localização: {job.location} | Modalidade: {job.modality} | Nível: {job.level}\n"
            f"- Descrição da vaga:\n---\n{job_desc[:9000]}\n---\n"
            f"{extra}\n"
            f"{_language_instruction(language)}\n"
            "Retorne o JSON completo conforme o schema ResumeContent."
        )

    schema = ResumeContent.model_json_schema()
    raw_json, used_model = await provider.generate_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        json_schema=schema,
        model=resolved_model,
        effort=resolved_effort,
    )

    content = ResumeContent.model_validate(raw_json)

    version = _next_version(db, job.id)
    resume_id = uuid.uuid4()
    pdf_filename = f"resume_{job.id.hex[:8]}_v{version}_{resume_id.hex[:6]}.pdf"

    # Automatically fit onto 1 single A4 page by stepping density if needed (no extra AI call)
    tex_source = ""
    compiled: dict = {}
    for density in ("normal", "compact", "ultra"):
        tex_source = render_resume_latex(content, density=density)
        compiled = await compile_tex_to_pdf(tex_source, pdf_filename, passes=2)
        if compiled["page_count"] <= 1:
            break

    record = GeneratedResume(
        id=resume_id,
        job_id=job.id,
        parent_id=parent_resume.id if parent_resume else None,
        version=version,
        provider=provider.provider_id,
        model=used_model,
        language=content.language,
        user_instructions=user_instructions.strip(),
        content_json=content.model_dump(),
        ai_notes_json=content.ai_notes.model_dump(),
        latex_source=tex_source,
        pdf_path=compiled["pdf_path"],
        page_count=compiled["page_count"],
        ats_text_valid=compiled["ats_text_valid"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


async def recompile_resume_latex(
    db: Session,
    resume: GeneratedResume,
    new_latex_source: str,
) -> GeneratedResume:
    """Recompile manually edited LaTeX source into a fresh PDF without invoking AI."""
    pdf_filename = f"resume_{resume.job_id.hex[:8]}_v{resume.version}_{resume.id.hex[:6]}.pdf"
    compiled = await compile_tex_to_pdf(new_latex_source, pdf_filename, passes=2)
    resume.latex_source = new_latex_source
    resume.pdf_path = compiled["pdf_path"]
    resume.page_count = compiled["page_count"]
    resume.ats_text_valid = compiled["ats_text_valid"]
    db.commit()
    db.refresh(resume)
    return resume
