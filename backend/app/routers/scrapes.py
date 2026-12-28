"""Scraping run trigger, live SSE streaming, cancellation, and history."""
from __future__ import annotations

import asyncio
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ScrapeRun
from app.schemas import ScrapeRunOut, ScrapeStartRequest
from app.scrapers.filters import default_filters_dict
from app.scrapers.runner import format_sse, scrape_manager

router = APIRouter(prefix="/api/scrapes", tags=["scrapes"])


@router.get("/default-filters")
def get_default_filters():
    return default_filters_dict()


@router.get("", response_model=list[ScrapeRunOut])
def list_scrape_runs(db: Session = Depends(get_db)):
    runs = db.execute(select(ScrapeRun).order_by(ScrapeRun.started_at.desc()).limit(50)).scalars().all()
    return [ScrapeRunOut.model_validate(r) for r in runs]


@router.get("/active")
def get_active_scrape():
    active_id = scrape_manager.get_active_run_id()
    return {"active_run_id": str(active_id) if active_id else None}


@router.post("", response_model=ScrapeRunOut, status_code=201)
def start_scrape(payload: ScrapeStartRequest):
    if not payload.filters.sources:
        raise HTTPException(status_code=400, detail="Selecione pelo menos uma fonte para iniciar a coleta.")
    try:
        run = scrape_manager.start(payload.filters)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return ScrapeRunOut.model_validate(run)


@router.get("/{run_id}", response_model=ScrapeRunOut)
def get_scrape_run(run_id: uuid.UUID, db: Session = Depends(get_db)):
    run = db.get(ScrapeRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Execução de coleta não encontrada.")
    return ScrapeRunOut.model_validate(run)


@router.post("/{run_id}/cancel")
def cancel_scrape(run_id: uuid.UUID):
    cancelled = scrape_manager.cancel(run_id)
    if not cancelled:
        raise HTTPException(status_code=400, detail="Coleta já finalizada ou não encontrada.")
    return {"ok": True}


@router.get("/{run_id}/stream")
async def stream_scrape(run_id: uuid.UUID, db: Session = Depends(get_db)):
    run = db.get(ScrapeRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Execução de coleta não encontrada.")

    state = scrape_manager.get_state(run_id)

    async def event_generator():
        if state is None:
            for line in (run.logs_text or "").splitlines():
                yield format_sse({"event": "log", "data": {"message": line}})
            yield format_sse(
                {
                    "event": "complete",
                    "data": {
                        "status": run.status,
                        "total_found": run.total_found,
                        "total_after_filters": run.total_after_filters,
                        "total_new_saved": run.total_new_saved,
                        "source_stats": run.source_stats_json,
                    },
                }
            )
            return

        loop = asyncio.get_running_loop()
        backlog, queue, done = state.subscribe(loop)
        try:
            for item in backlog:
                yield format_sse(item)
            if done:
                return
            while True:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=20.0)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                if item is None:
                    break
                yield format_sse(item)
        finally:
            state.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
