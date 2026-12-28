"""Knowledge base CRUD, file upload extraction, and consolidated AI context preview."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Job, KnowledgeDocument
from app.schemas import (
    KnowledgeDocCreate,
    KnowledgeDocOut,
    KnowledgeDocUpdate,
    KnowledgeRecommendationOut,
    LanguageOption,
)
from app.services.knowledge_service import (
    build_ai_context,
    recommend_knowledge_for_job,
    save_uploaded_document,
    seed_initial_data,
)

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("", response_model=list[KnowledgeDocOut])
def list_knowledge_docs(db: Session = Depends(get_db)):
    docs = (
        db.execute(
            select(KnowledgeDocument).order_by(
                KnowledgeDocument.sort_order.asc(), KnowledgeDocument.created_at.asc()
            )
        )
        .scalars()
        .all()
    )
    return [KnowledgeDocOut.model_validate(d) for d in docs]


@router.get("/context-preview")
def preview_ai_context(db: Session = Depends(get_db)):
    return build_ai_context(db)


@router.get("/recommend/{job_id}", response_model=KnowledgeRecommendationOut)
def recommend_for_job(
    job_id: uuid.UUID,
    language: LanguageOption = "auto",
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    return recommend_knowledge_for_job(db, job, language=language)


@router.post("/reseed")
def reseed_docs(db: Session = Depends(get_db)):
    return seed_initial_data(db)


@router.post("", response_model=KnowledgeDocOut, status_code=201)
def create_knowledge_doc(payload: KnowledgeDocCreate, db: Session = Depends(get_db)):
    doc = KnowledgeDocument(
        title=payload.title.strip(),
        doc_type=payload.doc_type.strip(),
        content_text=payload.content_text,
        is_active=payload.is_active,
        sort_order=payload.sort_order,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return KnowledgeDocOut.model_validate(doc)


@router.post("/upload", response_model=KnowledgeDocOut, status_code=201)
async def upload_knowledge_file(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    doc_type: str = Form(default="resume_upload"),
    is_active: bool = Form(default=True),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    try:
        doc = save_uploaded_document(
            db=db,
            filename=file.filename or "documento.txt",
            content_bytes=raw,
            mime_type=file.content_type,
            title=title.strip() or None,
            doc_type=doc_type.strip() or "resume_upload",
            is_active=is_active,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return KnowledgeDocOut.model_validate(doc)


@router.patch("/{doc_id}", response_model=KnowledgeDocOut)
def update_knowledge_doc(doc_id: uuid.UUID, payload: KnowledgeDocUpdate, db: Session = Depends(get_db)):
    doc = db.get(KnowledgeDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")

    if payload.title is not None:
        doc.title = payload.title.strip()
    if payload.doc_type is not None:
        doc.doc_type = payload.doc_type.strip()
    if payload.content_text is not None:
        doc.content_text = payload.content_text
    if payload.is_active is not None:
        doc.is_active = payload.is_active
    if payload.sort_order is not None:
        doc.sort_order = payload.sort_order

    db.commit()
    db.refresh(doc)
    return KnowledgeDocOut.model_validate(doc)


@router.delete("/{doc_id}", status_code=204)
def delete_knowledge_doc(doc_id: uuid.UUID, db: Session = Depends(get_db)):
    doc = db.get(KnowledgeDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")
    db.delete(doc)
    db.commit()
