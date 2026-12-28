"""Resume generation (ATS LaTeX), feedback regeneration, manual recompilation, and PDF/.tex download."""
from __future__ import annotations

import os
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import GeneratedResume, Job
from app.schemas import ResumeGenerateRequest, ResumeOut, ResumeRecompileRequest, ResumeRegenerateRequest
from app.services.ai_providers.base import AIProviderError
from app.services.latex_service import LatexCompileError
from app.services.resume_service import generate_resume_for_job, recompile_resume_latex

router = APIRouter(tags=["resumes"])


@router.get("/api/jobs/{job_id}/resumes", response_model=list[ResumeOut])
def list_job_resumes(job_id: uuid.UUID, db: Session = Depends(get_db)):
    rows = (
        db.execute(
            select(GeneratedResume)
            .where(GeneratedResume.job_id == job_id)
            .order_by(GeneratedResume.version.desc())
        )
        .scalars()
        .all()
    )
    return [ResumeOut.model_validate(r) for r in rows]


@router.post("/api/jobs/{job_id}/resumes/generate", response_model=ResumeOut, status_code=201)
async def generate_resume(job_id: uuid.UUID, payload: ResumeGenerateRequest, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    try:
        record = await generate_resume_for_job(
            db=db,
            job=job,
            provider_id=payload.provider,
            model=payload.model,
            language=payload.language,
            user_instructions=payload.user_instructions,
            knowledge_doc_ids=payload.knowledge_doc_ids,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except LatexCompileError as exc:
        raise HTTPException(status_code=422, detail={"message": str(exc), "log": exc.log}) from exc
    return ResumeOut.model_validate(record)


@router.post("/api/jobs/{job_id}/resumes/{resume_id}/regenerate", response_model=ResumeOut, status_code=201)
async def regenerate_resume(
    job_id: uuid.UUID,
    resume_id: uuid.UUID,
    payload: ResumeRegenerateRequest,
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    parent = db.get(GeneratedResume, resume_id)
    if not parent or parent.job_id != job_id:
        raise HTTPException(status_code=404, detail="Versão anterior do currículo não encontrada.")

    try:
        record = await generate_resume_for_job(
            db=db,
            job=job,
            provider_id=payload.provider,
            model=payload.model,
            language=payload.language,
            user_instructions=payload.user_instructions,
            parent_resume=parent,
            knowledge_doc_ids=payload.knowledge_doc_ids,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except LatexCompileError as exc:
        raise HTTPException(status_code=422, detail={"message": str(exc), "log": exc.log}) from exc
    return ResumeOut.model_validate(record)


@router.post("/api/resumes/{resume_id}/recompile", response_model=ResumeOut)
async def recompile_resume(
    resume_id: uuid.UUID,
    payload: ResumeRecompileRequest,
    db: Session = Depends(get_db),
):
    resume = db.get(GeneratedResume, resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Currículo não encontrado.")
    try:
        updated = await recompile_resume_latex(db, resume, payload.latex_source)
    except LatexCompileError as exc:
        raise HTTPException(status_code=422, detail={"message": str(exc), "log": exc.log}) from exc
    return ResumeOut.model_validate(updated)


@router.get("/api/resumes/{resume_id}/pdf")
def get_resume_pdf(resume_id: uuid.UUID, download: bool = False, db: Session = Depends(get_db)):
    resume = db.get(GeneratedResume, resume_id)
    if not resume or not resume.pdf_path or not os.path.exists(resume.pdf_path):
        raise HTTPException(status_code=404, detail="PDF do currículo não encontrado.")
    filename = "abiliogama_curriculo.pdf"
    disposition = "attachment" if download else "inline"
    return FileResponse(
        path=resume.pdf_path,
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disposition}; filename="{filename}"'},
    )


@router.get("/api/resumes/{resume_id}/tex")
def get_resume_tex(resume_id: uuid.UUID, db: Session = Depends(get_db)):
    resume = db.get(GeneratedResume, resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Currículo não encontrado.")
    filename = "abiliogama_curriculo.tex"
    return PlainTextResponse(
        content=resume.latex_source,
        media_type="application/x-tex; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
