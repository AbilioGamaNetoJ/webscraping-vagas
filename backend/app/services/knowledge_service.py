"""Knowledge base CRUD, file text extraction, questionnaire parsing, and idempotent seeding."""
from __future__ import annotations

import os
import re
import shutil
import uuid
from pathlib import Path

from typing import Literal

from docx import Document as DocxDocument
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import REPO_ROOT, SEED_DIR, UPLOADS_DIR
from app.models import FilterPreset, Job, KnowledgeDocument
from app.scrapers.filters import default_filters_dict

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md", ".txt"}
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB

MARCADOR_LACUNA = "[PREENCHER:"

DEFAULT_AI_RULES = f"""REGRAS OBRIGATÓRIAS DE VERACIDADE, TOM E ATS:
1. Use SOMENTE fatos presentes nos documentos ativos da Base de Conhecimento. Nunca invente experiência, empresa, métrica, certificação, tempo de uso de tecnologia ou resultado.
2. Data oficial de atuação como Desenvolvedor Full Stack Freelancer/Autônomo: Outubro de 2023 até o momento (prevalece sobre qualquer documento anterior que cite outubro de 2025).
3. Se faltar informação pessoal para responder a um requisito (pretensão salarial, disponibilidade, recomendador, motivação específica), use o marcador {MARCADOR_LACUNA} descrição do que falta] — nunca invente.
4. Repositórios de projetos de clientes pagos (ArtAço Sustentável, Rede Prolar Móveis, Sabor Ilhéu, Nando Studio Barbearia, Centro Estético Patrícia Back, Codex Create, Codex CRM) são PRIVADOS: nunca ofereça link de repositório para eles, apenas o link do site publicado quando existir. Somente projetos técnicos abertos (ex.: Rei do Picadão, Dashboard Administrativo, Biblioteca, Prospector de Negócios Locais) têm link de repositório público.
5. Não lidere o currículo nem a carta com a experiência de docência em vagas de desenvolvimento de software; ela entra como experiência complementar e diferencial de comunicação técnica.
6. Otimização ATS: incorpore de forma natural e honesta as palavras-chave técnicas literais da descrição da vaga que realmente constam na base de conhecimento; priorize entregas concretas e mantenha o currículo enxuto para caber em 1 página A4.
7. Tom de voz: direto, objetivo, frases curtas, ancorado em entrega real (projeto + tecnologia + resultado). Sem clichês ("apaixonado por tecnologia"), sem emojis no corpo do currículo ou carta.
8. Idioma: português do Brasil por padrão, ou inglês se a vaga estiver claramente em inglês ou se o usuário solicitar inglês."""


def extract_text_from_file(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in {".md", ".txt"}:
        return path.read_text(encoding="utf-8", errors="replace").strip()

    if ext == ".pdf":
        reader = PdfReader(str(path))
        chunks = []
        for page in reader.pages:
            chunks.append(page.extract_text() or "")
        return "\n\n".join(c.strip() for c in chunks if c.strip()).strip()

    if ext == ".docx":
        doc = DocxDocument(str(path))
        lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_txt:
                    lines.append(row_txt)
        return "\n".join(lines).strip()

    raise ValueError(f"Extensão não suportada: {ext}")


def parse_answered_questionnaire(text: str) -> tuple[list[tuple[str, str]], int]:
    """Extract only answered questions from questionario.md to avoid prompting AI to hallucinate blanks."""
    if not text:
        return [], 0

    starts = [m.start() for m in re.finditer(r"^\*\*\d+\.\d+ —", text, re.MULTILINE)]
    answered: list[tuple[str, str]] = []
    total = len(starts)

    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(text)
        block = text[start:end]
        parts = re.split(r"^R:", block, maxsplit=1, flags=re.MULTILINE)
        if len(parts) < 2:
            continue

        question = re.sub(r"[*\n]+", " ", parts[0]).strip()
        answer_lines: list[str] = []
        for line in parts[1].splitlines():
            stripped = line.strip()
            if stripped in ("---", "") and answer_lines:
                break
            if stripped.startswith(("#", "**", "---")):
                break
            if stripped:
                answer_lines.append(stripped)

        answer = " ".join(answer_lines).strip()
        if answer and answer.lower() != "pular":
            answered.append((question, answer))

    return answered, total


def _assemble_context_from_docs(docs: list[KnowledgeDocument]) -> dict:
    rules_parts: list[str] = []
    context_parts: list[str] = []
    answered_count = 0
    total_questions = 0
    active_titles: list[str] = []

    for doc in docs:
        active_titles.append(doc.title)
        if doc.doc_type == "ai_rules":
            rules_parts.append(doc.content_text.strip())
            continue

        if doc.doc_type == "questionnaire":
            answered, total = parse_answered_questionnaire(doc.content_text)
            answered_count = len(answered)
            total_questions = total
            if answered:
                section = ["# RESPOSTAS PESSOAIS DO CANDIDATO"]
                for q, a in answered:
                    section.append(f"\nP: {q}\nR: {a}")
                context_parts.append("\n".join(section))
            else:
                context_parts.append(
                    "# ATENÇÃO (QUESTIONÁRIO PESSOAL)\n"
                    "As perguntas pessoais ainda não foram respondidas. Para pretensão salarial, "
                    f"disponibilidade ou preferências ausentes, use {MARCADOR_LACUNA} ...]."
                )
            continue

        body = (doc.content_text or "").strip()
        if body:
            context_parts.append(f"# DOCUMENTO: {doc.title} ({doc.doc_type})\n\n{body}")

    rules_text = "\n\n".join(rules_parts) if rules_parts else DEFAULT_AI_RULES
    context_text = "\n\n---\n\n".join(context_parts)
    return {
        "rules": rules_text,
        "context": context_text,
        "active_documents": active_titles,
        "selected_doc_ids": [str(d.id) for d in docs],
        "questionnaire_answered": answered_count,
        "questionnaire_total": total_questions,
        "total_chars": len(rules_text) + len(context_text),
    }


def build_ai_context(db: Session) -> dict:
    """Assemble active knowledge documents into a clean prompt context + metadata."""
    docs = (
        db.execute(
            select(KnowledgeDocument)
            .where(KnowledgeDocument.is_active.is_(True))
            .order_by(KnowledgeDocument.sort_order.asc(), KnowledgeDocument.created_at.asc())
        )
        .scalars()
        .all()
    )
    return _assemble_context_from_docs(list(docs))


_TEACHING_TITLE_RE = re.compile(
    r"\b(professor|professora|docente|docência|instrutor|instrutora|educador|educadora|teacher|instructor|lecturer|tutor|pedag[oó]g\w*)\b",
    re.IGNORECASE,
)
_TEACHING_DESC_RE = re.compile(
    r"\b(professor|professora|docente|docência|sala de aula|plano de aula|ensino fundamental|ensino m[eé]dio|rob[oó]tica educacional|aulas de inform[aá]tica|aulas de programa[cç][aã]o|escola|col[eé]gio|pedag[oó]gic\w*)\b",
    re.IGNORECASE,
)
_EN_MARKERS_RE = re.compile(
    r"\b(requirements|responsibilities|qualifications|experience with|we are looking for|software engineer|full[- ]?stack developer|frontend developer|backend developer|about the role|you will|what you['’]ll|nice to have|skills|benefits|must have|strong knowledge)\b",
    re.IGNORECASE,
)
_PT_MARKERS_RE = re.compile(
    r"\b(vaga|requisitos|experi[eê]ncia|conhecimento|desenvolvedor|desenvolvedora|empresa|benef[ií]cios|atua[cç][aã]o|atividades|diferenciais|responsabilidades|contrata[cç][aã]o|remoto|h[ií]brido|presencial|sal[aá]rio|candidato)\b",
    re.IGNORECASE,
)
_TEACHING_DOC_RE = re.compile(
    r"(professor|docent|ensino|pedagog|rob[oó]tica|teacher|instrutor)",
    re.IGNORECASE,
)


def detect_job_profile(title: str, description: str) -> Literal["teaching", "dev"]:
    """Detect whether a job is a teaching/education role or a software engineering role."""
    if _TEACHING_TITLE_RE.search(title or ""):
        return "teaching"
    desc_hits = len(_TEACHING_DESC_RE.findall(description or ""))
    if desc_hits >= 3:
        return "teaching"
    return "dev"


def detect_job_language(
    title: str,
    description: str,
    requested_language: str = "auto",
) -> Literal["pt-BR", "en"]:
    """Detect target resume/letter language from job text or explicit user choice."""
    if requested_language == "en":
        return "en"
    if requested_language == "pt-BR":
        return "pt-BR"

    combined = f"{title or ''}\n{description or ''}"
    en_score = len(_EN_MARKERS_RE.findall(combined))
    pt_score = len(_PT_MARKERS_RE.findall(combined))
    if en_score >= 2 and en_score > pt_score:
        return "en"
    return "pt-BR"


def _is_teaching_doc(doc: KnowledgeDocument) -> bool:
    haystack = f"{doc.slug or ''} {doc.title or ''} {doc.original_filename or ''}"
    return bool(_TEACHING_DOC_RE.search(haystack))


def select_knowledge_docs_for_job(
    all_docs: list[KnowledgeDocument],
    title: str,
    description: str,
    language: str = "auto",
) -> dict:
    """Automatically choose the most relevant knowledge base documents for a specific job."""
    profile = detect_job_profile(title, description)
    target_lang = detect_job_language(title, description, language)

    has_pt_base = any(d.doc_type == "resume_base_pt" and d.is_active for d in all_docs)
    has_en_base = any(d.doc_type == "resume_base_en" and d.is_active for d in all_docs)

    selected: list[KnowledgeDocument] = []
    for doc in all_docs:
        if doc.doc_type == "ai_rules":
            if doc.is_active:
                selected.append(doc)
            continue

        if doc.doc_type == "resume_base_en":
            if doc.is_active and (target_lang == "en" or not has_pt_base):
                selected.append(doc)
            continue

        if doc.doc_type == "resume_base_pt":
            if doc.is_active and (target_lang == "pt-BR" or not has_en_base):
                selected.append(doc)
            continue

        if _is_teaching_doc(doc):
            if profile == "teaching":
                selected.append(doc)
            continue

        if doc.is_active:
            selected.append(doc)

    if profile == "teaching":
        reason = (
            f"Vaga de docência/educação detectada ({target_lang}) — "
            "currículo de professor incluído automaticamente."
        )
    elif target_lang == "en":
        reason = (
            "Vaga técnica em inglês — priorizando Base Resume (EN) e persona factual "
            "para economizar contexto."
        )
    else:
        reason = (
            "Vaga técnica em português — priorizando Currículo Base (PT-BR), "
            "persona factual e questionário."
        )

    return {
        "detected_profile": profile,
        "detected_language": target_lang,
        "reason": reason,
        "selected_docs": selected,
    }


def recommend_knowledge_for_job(
    db: Session,
    job: Job,
    language: str = "auto",
) -> dict:
    """Return smart per-job document recommendations and full document metadata for UI selection."""
    all_docs = list(
        db.execute(
            select(KnowledgeDocument).order_by(
                KnowledgeDocument.sort_order.asc(), KnowledgeDocument.created_at.asc()
            )
        )
        .scalars()
        .all()
    )
    result = select_knowledge_docs_for_job(
        all_docs=all_docs,
        title=job.title,
        description=job.description,
        language=language,
    )
    rec_ids = {d.id for d in result["selected_docs"]}
    return {
        "detected_profile": result["detected_profile"],
        "detected_language": result["detected_language"],
        "reason": result["reason"],
        "recommended_doc_ids": [d.id for d in result["selected_docs"]],
        "documents": [
            {
                "id": d.id,
                "title": d.title,
                "doc_type": d.doc_type,
                "is_active": d.is_active,
                "recommended": d.id in rec_ids,
                "chars": len(d.content_text or ""),
            }
            for d in all_docs
        ],
    }


def build_ai_context_for_job(
    db: Session,
    job: Job,
    language: str = "auto",
    doc_ids: list[uuid.UUID] | None = None,
) -> dict:
    """Build job-tailored AI context using automatic selection or explicit user document overrides."""
    all_docs = list(
        db.execute(
            select(KnowledgeDocument).order_by(
                KnowledgeDocument.sort_order.asc(), KnowledgeDocument.created_at.asc()
            )
        )
        .scalars()
        .all()
    )
    auto = select_knowledge_docs_for_job(
        all_docs=all_docs,
        title=job.title,
        description=job.description,
        language=language,
    )

    if doc_ids is not None:
        requested = set(doc_ids)
        chosen = [
            d
            for d in all_docs
            if d.id in requested or (d.doc_type == "ai_rules" and d.is_active)
        ]
        ctx = _assemble_context_from_docs(chosen)
        ctx["selection_mode"] = "manual"
        ctx["detected_profile"] = auto["detected_profile"]
        ctx["detected_language"] = auto["detected_language"]
        ctx["reason"] = "Seleção manual de documentos aplicada para esta vaga."
        return ctx

    ctx = _assemble_context_from_docs(auto["selected_docs"])
    ctx["selection_mode"] = "auto"
    ctx["detected_profile"] = auto["detected_profile"]
    ctx["detected_language"] = auto["detected_language"]
    ctx["reason"] = auto["reason"]
    return ctx


def save_uploaded_document(
    db: Session,
    filename: str,
    content_bytes: bytes,
    mime_type: str | None,
    title: str | None = None,
    doc_type: str = "resume_upload",
    is_active: bool = True,
) -> KnowledgeDocument:
    if len(content_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Arquivo excede o limite de 15 MB.")

    safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", os.path.basename(filename))
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Tipo de arquivo não suportado ({ext}). Use PDF, DOCX, MD ou TXT.")

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    stored_path = UPLOADS_DIR / f"{uuid.uuid4().hex}_{safe_name}"
    stored_path.write_bytes(content_bytes)

    extracted = extract_text_from_file(stored_path)

    doc = KnowledgeDocument(
        title=(title or Path(filename).stem)[:200],
        doc_type=doc_type,
        content_text=extracted,
        original_filename=filename[:255],
        file_path=str(stored_path),
        mime_type=mime_type,
        is_active=is_active,
        sort_order=60,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def _normalize_persona_date(text: str) -> str:
    """Apply confirmed user decision: Outubro de 2023 is the official Freelancer start date."""
    return text.replace("Out/2025 – atual", "Out/2023 – atual").replace("out/2025", "out/2023")


def seed_initial_data(db: Session) -> dict[str, int]:
    """Idempotently seed default filter preset and candidate knowledge base documents."""
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    created_presets = 0
    created_docs = 0

    # 1. Default filter preset
    existing_preset = db.execute(
        select(FilterPreset).where(FilterPreset.name == "Full Stack JS/TS — Florianópolis + Remoto")
    ).scalar_one_or_none()
    if not existing_preset:
        db.add(
            FilterPreset(
                name="Full Stack JS/TS — Florianópolis + Remoto",
                is_default=True,
                filters_json=default_filters_dict(),
            )
        )
        created_presets += 1

    # 2. Seed documents (slug ensures idempotency)
    def upsert_seed_doc(
        slug: str,
        title: str,
        doc_type: str,
        source_path: Path | None,
        fallback_text: str | None,
        is_active: bool,
        sort_order: int,
        transform=None,
    ) -> None:
        nonlocal created_docs
        existing = db.execute(
            select(KnowledgeDocument).where(KnowledgeDocument.slug == slug)
        ).scalar_one_or_none()
        if existing:
            return

        content_text = fallback_text or ""
        stored_path = None
        original_filename = None
        mime_type = "text/markdown"

        if source_path and source_path.exists():
            original_filename = source_path.name
            ext = source_path.suffix.lower()
            mime_map = {
                ".md": "text/markdown",
                ".txt": "text/plain",
                ".pdf": "application/pdf",
                ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            }
            mime_type = mime_map.get(ext, "application/octet-stream")
            content_text = extract_text_from_file(source_path)
            if transform:
                content_text = transform(content_text)
            dest = UPLOADS_DIR / f"seed_{slug}{ext}"
            shutil.copy2(source_path, dest)
            stored_path = str(dest)
        elif not content_text:
            return

        db.add(
            KnowledgeDocument(
                slug=slug,
                title=title,
                doc_type=doc_type,
                content_text=content_text,
                original_filename=original_filename,
                file_path=stored_path,
                mime_type=mime_type,
                is_active=is_active,
                sort_order=sort_order,
            )
        )
        created_docs += 1

    persona_path = SEED_DIR / "persona_base.md"
    if not persona_path.exists():
        persona_path = REPO_ROOT / "vagas-bot" / "persona" / "persona_base.md"

    questionario_path = SEED_DIR / "questionario.md"
    if not questionario_path.exists():
        questionario_path = REPO_ROOT / "vagas-bot" / "persona" / "questionario.md"

    upsert_seed_doc(
        slug="ai_rules",
        title="Regras da IA & Otimização ATS",
        doc_type="ai_rules",
        source_path=None,
        fallback_text=DEFAULT_AI_RULES,
        is_active=True,
        sort_order=5,
    )
    upsert_seed_doc(
        slug="curriculo_dev_pt",
        title="Currículo Base — Desenvolvedor Full Stack (PT-BR)",
        doc_type="resume_base_pt",
        source_path=REPO_ROOT / "curriculo_abilio_gama.md",
        fallback_text=None,
        is_active=True,
        sort_order=10,
    )
    upsert_seed_doc(
        slug="curriculo_dev_en",
        title="Base Resume — Full Stack Developer (EN)",
        doc_type="resume_base_en",
        source_path=REPO_ROOT / "resume_abilio_gama_en.md",
        fallback_text=None,
        is_active=True,
        sort_order=15,
    )
    upsert_seed_doc(
        slug="persona_base",
        title="Persona & Projetos Detalhados (Base Factual)",
        doc_type="persona_base",
        source_path=persona_path,
        fallback_text=None,
        is_active=True,
        sort_order=20,
        transform=_normalize_persona_date,
    )
    upsert_seed_doc(
        slug="questionario",
        title="Questionário Pessoal (Tom, Motivação e Condições)",
        doc_type="questionnaire",
        source_path=questionario_path,
        fallback_text=None,
        is_active=True,
        sort_order=25,
    )
    upsert_seed_doc(
        slug="curriculo_professor_pdf",
        title="Currículo — Professor de Informática, Programação e Robótica (PDF)",
        doc_type="resume_upload",
        source_path=REPO_ROOT / "curriculo_professor_abilio_gama.pdf",
        fallback_text=None,
        is_active=False,  # Off by default so dev resumes stay focused; 1-click toggle for teaching roles
        sort_order=40,
    )
    upsert_seed_doc(
        slug="curriculo_digitro_docx",
        title="Currículo Referência — Dígitro (DOCX)",
        doc_type="resume_upload",
        source_path=REPO_ROOT / "curriculo_abilio_gama_digitro.docx",
        fallback_text=None,
        is_active=False,  # Inactive by default to avoid duplicating curriculo_dev_pt tokens
        sort_order=45,
    )

    db.commit()
    return {"presets_created": created_presets, "docs_created": created_docs}
