"""Cover letter (1st person) and Recommendation letter (3rd person) generation + LaTeX PDF export."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import GeneratedLetter, Job
from app.schemas import LetterStructuredOutput, RecommenderInfo
from app.services.ai_providers.router import resolve_provider
from app.services.knowledge_service import build_ai_context_for_job
from app.services.latex_service import compile_tex_to_pdf, render_letter_latex


def _language_instruction(language: str) -> str:
    if language == "en":
        return "Escreva a carta inteira em INGLÊS (language='en')."
    if language == "pt-BR":
        return "Escreva a carta inteira em PORTUGUÊS DO BRASIL (language='pt-BR')."
    return (
        "Detecte o idioma da vaga: se a vaga estiver em inglês, escreva em inglês (language='en'); "
        "caso contrário, em português do Brasil (language='pt-BR')."
    )


def _format_letter_plain_text(letter: LetterStructuredOutput) -> str:
    parts = [letter.salutation.strip(), ""]
    for p in letter.paragraphs:
        if p.strip():
            parts.append(p.strip())
            parts.append("")
    parts.append(letter.closing.strip())
    parts.append(letter.signature_name.strip())
    if letter.signature_subtitle.strip():
        parts.append(letter.signature_subtitle.strip())
    return "\n".join(parts).strip()


def _next_version(db: Session, job_id: uuid.UUID, letter_type: str) -> int:
    current = db.execute(
        select(func.max(GeneratedLetter.version)).where(
            GeneratedLetter.job_id == job_id,
            GeneratedLetter.letter_type == letter_type,
        )
    ).scalar()
    return (current or 0) + 1


async def generate_letter_for_job(
    db: Session,
    job: Job,
    letter_type: str = "cover_letter",
    provider_id: str | None = None,
    model: str | None = None,
    language: str = "auto",
    user_instructions: str = "",
    recommender_info: RecommenderInfo | None = None,
    parent_letter: GeneratedLetter | None = None,
    knowledge_doc_ids: list[uuid.UUID] | None = None,
) -> GeneratedLetter:
    ai_context = build_ai_context_for_job(
        db,
        job=job,
        language=language,
        doc_ids=knowledge_doc_ids,
    )
    provider, resolved_model, resolved_effort = resolve_provider(db, provider_id, model)
    rec = recommender_info or RecommenderInfo()

    system_prompt = (
        "Você redige cartas profissionais de alta precisão para processos seletivos.\n\n"
        f"{ai_context['rules']}\n\n"
        f"# BASE DE CONHECIMENTO ATIVA DO CANDIDATO\n\n{ai_context['context']}"
    )

    job_desc = (job.description or "").strip() or "(Descrição completa não informada; use título, empresa, nível e modalidade.)"

    if letter_type == "recommendation_letter":
        mode_block = (
            "TIPO DE DOCUMENTO: CARTA DE RECOMENDAÇÃO (escrita em 3ª pessoa sobre Abílio Gama Neto Junior).\n"
            f"Dados informados do recomendador:\n"
            f"- Nome: {rec.name or '[PREENCHER: Nome do recomendador]'}\n"
            f"- Cargo: {rec.role or '[PREENCHER: Cargo]'}\n"
            f"- Empresa/Contexto: {rec.organization or '[PREENCHER: Empresa ou projeto]'}\n"
            f"- Relação com o candidato: {rec.relationship or '[PREENCHER: Ex-gestor / cliente / coordenação]'}\n"
            f"- Contato: {rec.contact or '[PREENCHER: E-mail ou telefone]'}\n"
            "Regras: ancore a recomendação em entregas e habilidades reais presentes na base de conhecimento; "
            "para dados do recomendador não informados, mantenha os marcadores [PREENCHER: ...] sem inventar."
        )
    else:
        mode_block = (
            "TIPO DE DOCUMENTO: CARTA DE APRESENTAÇÃO / COVER LETTER (escrita em 1ª pessoa como Abílio Gama Neto Junior).\n"
            "Conecte diretamente os requisitos da vaga aos projetos em produção e projetos técnicos reais do candidato. "
            "Mantenha 3 a 4 parágrafos objetivos e convincentes, sem clichês."
        )

    revision_block = ""
    if parent_letter is not None:
        revision_block = (
            f"\nVERSÃO ANTERIOR (v{parent_letter.version}):\n---\n{parent_letter.content_text}\n---\n"
            "Refaça corrigindo exatamente as instruções de revisão abaixo.\n"
        )

    instr_block = (
        f"\nINSTRUÇÕES DO USUÁRIO:\n{user_instructions.strip()}\n"
        if user_instructions.strip()
        else ""
    )

    user_prompt = (
        f"{mode_block}\n\n"
        f"VAGA ALVO:\n"
        f"- Título: {job.title}\n"
        f"- Empresa: {job.company}\n"
        f"- Localização: {job.location} | Modalidade: {job.modality} | Nível: {job.level}\n"
        f"- Descrição:\n---\n{job_desc[:8000]}\n---\n"
        f"{revision_block}"
        f"{instr_block}\n"
        f"{_language_instruction(language)}\n"
        "Retorne o JSON estruturado conforme o schema LetterStructuredOutput."
    )

    schema = LetterStructuredOutput.model_json_schema()
    raw_json, used_model = await provider.generate_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        json_schema=schema,
        model=resolved_model,
        effort=resolved_effort,
    )
    structured = LetterStructuredOutput.model_validate(raw_json)
    plain_text = _format_letter_plain_text(structured)

    header_name = (
        rec.name.strip() if (letter_type == "recommendation_letter" and rec.name.strip()) else "Abílio Gama Neto Junior"
    )
    header_contact = (
        " · ".join(p for p in [rec.role, rec.organization, rec.contact] if p.strip())
        if letter_type == "recommendation_letter"
        else "Florianópolis, SC · +55 48 98874-3897 · abiliogamadev@gmail.com · abiliogama.dev/pt"
    )

    tex_source = render_letter_latex(
        letter=structured,
        header_name=header_name,
        header_contact=header_contact,
        job_title=job.title,
        company=job.company,
        letter_type=letter_type,
    )

    version = _next_version(db, job.id, letter_type)
    letter_id = uuid.uuid4()
    pdf_filename = f"letter_{letter_type}_{job.id.hex[:8]}_v{version}_{letter_id.hex[:6]}.pdf"
    compiled = await compile_tex_to_pdf(tex_source, pdf_filename, passes=1)

    record = GeneratedLetter(
        id=letter_id,
        job_id=job.id,
        parent_id=parent_letter.id if parent_letter else None,
        letter_type=letter_type,
        version=version,
        provider=provider.provider_id,
        model=used_model,
        language=structured.language,
        user_instructions=user_instructions.strip(),
        recommender_info_json=rec.model_dump(),
        content_text=plain_text,
        latex_source=tex_source,
        pdf_path=compiled["pdf_path"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


async def update_letter_text_and_pdf(
    db: Session,
    letter: GeneratedLetter,
    new_content_text: str,
) -> GeneratedLetter:
    """Save manual text edits and recompile a clean PDF from the edited text."""
    lines = [ln.strip() for ln in new_content_text.strip().splitlines()]
    blocks: list[str] = []
    buf: list[str] = []
    for ln in lines:
        if not ln:
            if buf:
                blocks.append(" ".join(buf))
                buf = []
        else:
            buf.append(ln)
    if buf:
        blocks.append(" ".join(buf))

    salutation = blocks[0] if blocks else ""
    body_paras = blocks[1:-1] if len(blocks) >= 3 else (blocks[1:] if len(blocks) > 1 else blocks)
    closing = blocks[-1] if len(blocks) >= 3 else ""

    job = letter.job
    rec = letter.recommender_info_json or {}
    structured = LetterStructuredOutput(
        language="en" if letter.language == "en" else "pt-BR",
        title=f"{job.title} — {job.company}",
        salutation=salutation,
        paragraphs=body_paras,
        closing=closing,
        signature_name=rec.get("name") or "Abílio Gama Neto Junior",
        signature_subtitle=rec.get("role") or "",
    )
    header_name = (
        rec.get("name")
        if (letter.letter_type == "recommendation_letter" and rec.get("name"))
        else "Abílio Gama Neto Junior"
    )
    header_contact = (
        " · ".join(p for p in [rec.get("role", ""), rec.get("organization", ""), rec.get("contact", "")] if p)
        if letter.letter_type == "recommendation_letter"
        else "Florianópolis, SC · +55 48 98874-3897 · abiliogamadev@gmail.com"
    )
    tex_source = render_letter_latex(
        letter=structured,
        header_name=header_name,
        header_contact=header_contact,
        job_title=job.title,
        company=job.company,
        letter_type=letter.letter_type,
    )
    pdf_filename = f"letter_{letter.letter_type}_{letter.job_id.hex[:8]}_v{letter.version}_{letter.id.hex[:6]}.pdf"
    compiled = await compile_tex_to_pdf(tex_source, pdf_filename, passes=1)

    letter.content_text = new_content_text.strip()
    letter.latex_source = tex_source
    letter.pdf_path = compiled["pdf_path"]
    db.commit()
    db.refresh(letter)
    return letter
