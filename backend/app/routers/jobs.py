"""Jobs CRUD, filtering, manual creation, and on-demand description extraction."""
from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import GeneratedLetter, GeneratedResume, Job
from app.schemas import JobCreateManual, JobListResponse, JobOut, JobUpdate
from app.scrapers.description_fetcher import fetch_job_description
from app.scrapers.filters import build_dedup_key

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _enrich_job(job: Job, resume_counts: dict[uuid.UUID, int], letter_counts: dict[uuid.UUID, int]) -> JobOut:
    data = JobOut.model_validate(job)
    data.resume_count = resume_counts.get(job.id, 0)
    data.letter_count = letter_counts.get(job.id, 0)
    return data


@router.get("", response_model=JobListResponse)
def list_jobs(
    q: str = Query(default="", description="Busca em título, empresa, localização ou descrição"),
    source: str = Query(default=""),
    modality: str = Query(default=""),
    level: str = Query(default=""),
    status: str = Query(default=""),
    has_resume: bool | None = Query(default=None),
    has_letter: bool | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Job)

    if q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Job.title.ilike(pattern),
                Job.company.ilike(pattern),
                Job.location.ilike(pattern),
                Job.description.ilike(pattern),
            )
        )
    if source.strip():
        stmt = stmt.where(Job.source == source.strip())
    if modality.strip():
        stmt = stmt.where(Job.modality == modality.strip())
    if level.strip():
        stmt = stmt.where(Job.level == level.strip())
    if status.strip():
        stmt = stmt.where(Job.status == status.strip())

    resume_sub = select(GeneratedResume.job_id).distinct()
    letter_sub = select(GeneratedLetter.job_id).distinct()

    if has_resume is True:
        stmt = stmt.where(Job.id.in_(resume_sub))
    elif has_resume is False:
        stmt = stmt.where(Job.id.notin_(resume_sub))

    if has_letter is True:
        stmt = stmt.where(Job.id.in_(letter_sub))
    elif has_letter is False:
        stmt = stmt.where(Job.id.notin_(letter_sub))

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar() or 0
    jobs = (
        db.execute(stmt.order_by(Job.created_at.desc()).limit(limit).offset(offset))
        .scalars()
        .all()
    )

    job_ids = [j.id for j in jobs]
    resume_counts: dict[uuid.UUID, int] = {}
    letter_counts: dict[uuid.UUID, int] = {}
    if job_ids:
        for jid, cnt in db.execute(
            select(GeneratedResume.job_id, func.count(GeneratedResume.id))
            .where(GeneratedResume.job_id.in_(job_ids))
            .group_by(GeneratedResume.job_id)
        ):
            resume_counts[jid] = int(cnt)
        for jid, cnt in db.execute(
            select(GeneratedLetter.job_id, func.count(GeneratedLetter.id))
            .where(GeneratedLetter.job_id.in_(job_ids))
            .group_by(GeneratedLetter.job_id)
        ):
            letter_counts[jid] = int(cnt)

    # Global KPI counts
    total_all = db.execute(select(func.count(Job.id))).scalar() or 0
    nova_count = db.execute(select(func.count(Job.id)).where(Job.status == "nova")).scalar() or 0
    candidatada_count = db.execute(select(func.count(Job.id)).where(Job.status == "candidatada")).scalar() or 0
    with_resume_count = db.execute(select(func.count(func.distinct(GeneratedResume.job_id)))).scalar() or 0
    with_letter_count = db.execute(select(func.count(func.distinct(GeneratedLetter.job_id)))).scalar() or 0

    return JobListResponse(
        items=[_enrich_job(j, resume_counts, letter_counts) for j in jobs],
        total=int(total),
        counts={
            "total": int(total_all),
            "nova": int(nova_count),
            "candidatada": int(candidatada_count),
            "with_resume": int(with_resume_count),
            "with_letter": int(with_letter_count),
        },
    )


@router.post("", response_model=JobOut, status_code=201)
def create_manual_job(payload: JobCreateManual, db: Session = Depends(get_db)):
    dedup_key = build_dedup_key(payload.title, payload.company)
    existing = db.execute(select(Job).where(Job.dedup_key == dedup_key)).scalar_one_or_none()
    if existing:
        dedup_key = f"{dedup_key}|{uuid.uuid4().hex[:6]}"

    job = Job(
        dedup_key=dedup_key,
        title=payload.title.strip(),
        company=payload.company.strip() or "N/A",
        location=payload.location.strip() or "N/A",
        modality=payload.modality.strip() or "Remota",
        level=payload.level.strip() or "Não especificado",
        source=payload.source.strip() or "Manual",
        link=payload.link.strip(),
        description=payload.description.strip(),
        description_source="manual" if payload.description.strip() else "none",
        notes=payload.notes.strip(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return _enrich_job(job, {}, {})


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    r_cnt = db.execute(select(func.count(GeneratedResume.id)).where(GeneratedResume.job_id == job_id)).scalar() or 0
    l_cnt = db.execute(select(func.count(GeneratedLetter.id)).where(GeneratedLetter.job_id == job_id)).scalar() or 0
    return _enrich_job(job, {job_id: int(r_cnt)}, {job_id: int(l_cnt)})


@router.patch("/{job_id}", response_model=JobOut)
def update_job(job_id: uuid.UUID, payload: JobUpdate, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")

    if payload.status is not None:
        job.status = payload.status
    if payload.notes is not None:
        job.notes = payload.notes
    if payload.description is not None:
        job.description = payload.description
        job.description_source = "manual" if payload.description.strip() else "none"
    if payload.level is not None:
        job.level = payload.level
    if payload.modality is not None:
        job.modality = payload.modality
    if payload.location is not None:
        job.location = payload.location

    db.commit()
    db.refresh(job)
    return get_job(job_id, db)


@router.delete("/{job_id}", status_code=204)
def delete_job(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")
    db.delete(job)
    db.commit()


@router.post("/{job_id}/fetch-description")
async def fetch_description_endpoint(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada.")

    success, text, message = await asyncio.to_thread(fetch_job_description, job.link, job.source)
    if success and text:
        job.description = text
        job.description_source = "scraped"
        job.description_fetched_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(job)

    return {
        "ok": success,
        "message": message,
        "description": job.description,
        "description_source": job.description_source,
    }
