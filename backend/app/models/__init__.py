"""SQLAlchemy ORM models for the local Jobs, Resumes, Letters & Knowledge Hub."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ScrapeRun(Base):
    __tablename__ = "scrape_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    filters_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    total_found: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_after_filters: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_new_saved: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source_stats_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    logs_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    jobs: Mapped[list["Job"]] = relationship("Job", back_populates="scrape_run")

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'cancelled')",
            name="ck_scrape_runs_status",
        ),
        Index("ix_scrape_runs_started_at", "started_at"),
    )


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dedup_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    company: Mapped[str] = mapped_column(String(200), nullable=False, default="N/A")
    location: Mapped[str] = mapped_column(String(200), nullable=False, default="N/A")
    modality: Mapped[str] = mapped_column(String(32), nullable=False, default="Presencial")
    level: Mapped[str] = mapped_column(String(48), nullable=False, default="Não especificado")
    source: Mapped[str] = mapped_column(String(48), nullable=False, default="Manual")
    published_at_raw: Mapped[str] = mapped_column(String(100), nullable=False, default="N/A")
    link: Mapped[str] = mapped_column(Text, nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    description_source: Mapped[str] = mapped_column(String(24), nullable=False, default="none")
    description_fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="nova")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    scrape_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("scrape_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )

    scrape_run: Mapped[ScrapeRun | None] = relationship("ScrapeRun", back_populates="jobs")
    resumes: Mapped[list["GeneratedResume"]] = relationship(
        "GeneratedResume",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="GeneratedResume.version.desc()",
    )
    letters: Mapped[list["GeneratedLetter"]] = relationship(
        "GeneratedLetter",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="GeneratedLetter.version.desc()",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('nova', 'salva', 'candidatada', 'entrevista', 'descartada')",
            name="ck_jobs_status",
        ),
        CheckConstraint(
            "description_source IN ('none', 'scraped', 'manual')",
            name="ck_jobs_description_source",
        ),
        Index("ix_jobs_status", "status"),
        Index("ix_jobs_source", "source"),
        Index("ix_jobs_modality", "modality"),
        Index("ix_jobs_level", "level"),
        Index("ix_jobs_created_at", "created_at"),
    )


class FilterPreset(Base):
    __tablename__ = "filter_presets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(140), nullable=False, unique=True)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    filters_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str | None] = mapped_column(String(120), nullable=True, unique=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(48), nullable=False, default="other")
    content_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )

    __table_args__ = (
        Index("ix_knowledge_documents_active_order", "is_active", "sort_order"),
    )


class GeneratedResume(Base):
    __tablename__ = "generated_resumes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generated_resumes.id", ondelete="SET NULL"),
        nullable=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    provider: Mapped[str] = mapped_column(String(48), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="auto")
    user_instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    content_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    ai_notes_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    latex_source: Mapped[str] = mapped_column(Text, nullable=False, default="")
    pdf_path: Mapped[str] = mapped_column(Text, nullable=False, default="")
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    ats_text_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    job: Mapped[Job] = relationship("Job", back_populates="resumes")

    __table_args__ = (
        UniqueConstraint("job_id", "version", name="uq_generated_resumes_job_version"),
        Index("ix_generated_resumes_job_id", "job_id"),
    )


class GeneratedLetter(Base):
    __tablename__ = "generated_letters"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generated_letters.id", ondelete="SET NULL"),
        nullable=True,
    )
    letter_type: Mapped[str] = mapped_column(String(32), nullable=False, default="cover_letter")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    provider: Mapped[str] = mapped_column(String(48), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="auto")
    user_instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    recommender_info_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    content_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    latex_source: Mapped[str] = mapped_column(Text, nullable=False, default="")
    pdf_path: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    job: Mapped[Job] = relationship("Job", back_populates="letters")

    __table_args__ = (
        CheckConstraint(
            "letter_type IN ('cover_letter', 'recommendation_letter')",
            name="ck_generated_letters_type",
        ),
        UniqueConstraint("job_id", "letter_type", "version", name="uq_generated_letters_job_type_version"),
        Index("ix_generated_letters_job_id", "job_id"),
    )


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )
