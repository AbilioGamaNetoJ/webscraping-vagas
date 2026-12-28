"""Cover letters & Recommendation letters generation, revision, editing, and PDF download."""
from __future__ import annotations

import os
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import GeneratedLetter, Job
from app.schemas import LetterGenerateRequest, LetterOut, LetterRegenerateRequest, LetterUpdateRequest, RecommenderInfo
from app.services.ai_providers.base import AIProviderError
from app.services.latex_service import LatexCompileError
from app.services.letter_service import generate_letter_for_job, update_letter_text_and_pdf

router = APIRouter(tags=["letters"])


@router.get("/api/jobs/{job_id}/letters", response_model=list[LetterOut])
def list_job_letters(job_id: uuid.UUID, db: Session = Depends(get_db)):
    rows = (
        db.execute(
            select(GeneratedLetter)
            .where(GeneratedLetter.job_id == job_id)
            .order_by(GeneratedLetter.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [LetterOut.model_validate(r) for r in rows]


@router.post("/api/jobs/{job_id}/letters/generate", response_model=LetterOut, status_code=201)
async def generate_letter(job_id: uuid.UUID, payload: LetterGenerateRequest, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    try:
        record = await generate_letter_for_job(
            db=db,
            job=job,
            letter_type=payload.letter_type,
            provider_id=payload.provider,
            model=payload.model,
            language=payload.language,
            user_instructions=payload.user_instructions,
            recommender_info=payload.recommender_info,
            knowledge_doc_ids=payload.knowledge_doc_ids,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except LatexCompileError as exc:
        raise HTTPException(status_code=422, detail={"message": str(exc), "log": exc.log}) from exc
    return LetterOut.model_validate(record)


@router.post("/api/jobs/{job_id}/letters/{letter_id}/regenerate", response_model=LetterOut, status_code=201)
async def regenerate_letter(
    job_id: uuid.UUID,
    letter_id: uuid.UUID,
    payload: LetterRegenerateRequest,
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    parent = db.get(GeneratedLetter, letter_id)
    if not parent or parent.job_id != job_id:
        raise HTTPException(status_code=404, detail="Carta anterior não encontrada.")

    rec_info = payload.recommender_info or RecommenderInfo(**(parent.recommender_info_json or {}))
    try:
        record = await generate_letter_for_job(
            db=db,
            job=job,
            letter_type=parent.letter_type,
            provider_id=payload.provider,
            model=payload.model,
            language=payload.language,
            user_instructions=payload.user_instructions,
            recommender_info=rec_info,
            parent_letter=parent,
            knowledge_doc_ids=payload.knowledge_doc_ids,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except LatexCompileError as exc:
        raise HTTPException(status_code=422, detail={"message": str(exc), "log": exc.log}) from exc
    return LetterOut.model_validate(record)


@router.patch("/api/letters/{letter_id}", response_model=LetterOut)
async def edit_letter(letter_id: uuid.UUID, payload: LetterUpdateRequest, db: Session = Depends(get_db)):
    letter = db.get(GeneratedLetter, letter_id)
    if not letter:
        raise HTTPException(status_code=404, detail="Carta não encontrada.")
    try:
        updated = await update_letter_text_and_pdf(db, letter, payload.content_text)
    except LatexCompileError as exc:
        raise HTTPException(status_code=422, detail={"message": str(exc), "log": exc.log}) from exc
    return LetterOut.model_validate(updated)


@router.get("/api/letters/{letter_id}/pdf")
def get_letter_pdf(letter_id: uuid.UUID, download: bool = True, db: Session = Depends(get_db)):
    letter = db.get(GeneratedLetter, letter_id)
    if not letter or not letter.pdf_path or not os.path.exists(letter.pdf_path):
        raise HTTPException(status_code=404, detail="PDF da carta não encontrado.")
    filename = (
        "abiliogama_carta_recomendacao.pdf"
        if letter.letter_type == "recommendation_letter"
        else "abiliogama_carta_apresentacao.pdf"
    )
    disposition = "attachment" if download else "inline"
    return FileResponse(
        path=letter.pdf_path,
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disposition}; filename="{filename}"'},
    )
