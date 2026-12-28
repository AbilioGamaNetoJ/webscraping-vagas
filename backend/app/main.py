"""FastAPI application entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import DATA_DIR, PDFS_DIR, UPLOADS_DIR, settings
from app.database import SessionLocal
from app.routers import ai, jobs, knowledge, letters, presets, resumes, scrapes
from app.services.knowledge_service import seed_initial_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    PDFS_DIR.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Vagas Hub — Web Scraping, Currículos ATS em LaTeX e Cartas",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        f"http://localhost:{settings.frontend_port}",
        f"http://127.0.0.1:{settings.frontend_port}",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(jobs.router)
app.include_router(scrapes.router)
app.include_router(presets.router)
app.include_router(knowledge.router)
app.include_router(resumes.router)
app.include_router(letters.router)
app.include_router(ai.router)
