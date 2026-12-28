"""Initial schema for Vagas Hub.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-28
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scrape_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("filters_json", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("total_found", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_after_filters", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_new_saved", sa.Integer, nullable=False, server_default="0"),
        sa.Column("source_stats_json", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("logs_text", sa.Text, nullable=False, server_default=""),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'cancelled')",
            name="ck_scrape_runs_status",
        ),
    )
    op.create_index("ix_scrape_runs_started_at", "scrape_runs", ["started_at"])

    op.create_table(
        "jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dedup_key", sa.String(512), nullable=False, unique=True),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("company", sa.String(200), nullable=False, server_default="N/A"),
        sa.Column("location", sa.String(200), nullable=False, server_default="N/A"),
        sa.Column("modality", sa.String(32), nullable=False, server_default="Presencial"),
        sa.Column("level", sa.String(48), nullable=False, server_default="Não especificado"),
        sa.Column("source", sa.String(48), nullable=False, server_default="Manual"),
        sa.Column("published_at_raw", sa.String(100), nullable=False, server_default="N/A"),
        sa.Column("link", sa.Text, nullable=False, server_default=""),
        sa.Column("description", sa.Text, nullable=False, server_default=""),
        sa.Column("description_source", sa.String(24), nullable=False, server_default="none"),
        sa.Column("description_fetched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="nova"),
        sa.Column("notes", sa.Text, nullable=False, server_default=""),
        sa.Column(
            "scrape_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("scrape_runs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('nova', 'salva', 'candidatada', 'entrevista', 'descartada')",
            name="ck_jobs_status",
        ),
        sa.CheckConstraint(
            "description_source IN ('none', 'scraped', 'manual')",
            name="ck_jobs_description_source",
        ),
    )
    op.create_index("ix_jobs_status", "jobs", ["status"])
    op.create_index("ix_jobs_source", "jobs", ["source"])
    op.create_index("ix_jobs_modality", "jobs", ["modality"])
    op.create_index("ix_jobs_level", "jobs", ["level"])
    op.create_index("ix_jobs_created_at", "jobs", ["created_at"])

    op.create_table(
        "filter_presets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(140), nullable=False, unique=True),
        sa.Column("is_default", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("filters_json", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "knowledge_documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("slug", sa.String(120), nullable=True, unique=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("doc_type", sa.String(48), nullable=False, server_default="other"),
        sa.Column("content_text", sa.Text, nullable=False, server_default=""),
        sa.Column("original_filename", sa.String(255), nullable=True),
        sa.Column("file_path", sa.Text, nullable=True),
        sa.Column("mime_type", sa.String(120), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("sort_order", sa.Integer, nullable=False, server_default="50"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_knowledge_documents_active_order", "knowledge_documents", ["is_active", "sort_order"])

    op.create_table(
        "generated_resumes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "job_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "parent_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("generated_resumes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("provider", sa.String(48), nullable=False),
        sa.Column("model", sa.String(120), nullable=False, server_default=""),
        sa.Column("language", sa.String(16), nullable=False, server_default="auto"),
        sa.Column("user_instructions", sa.Text, nullable=False, server_default=""),
        sa.Column("content_json", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("ai_notes_json", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("latex_source", sa.Text, nullable=False, server_default=""),
        sa.Column("pdf_path", sa.Text, nullable=False, server_default=""),
        sa.Column("page_count", sa.Integer, nullable=False, server_default="1"),
        sa.Column("ats_text_valid", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("job_id", "version", name="uq_generated_resumes_job_version"),
    )
    op.create_index("ix_generated_resumes_job_id", "generated_resumes", ["job_id"])

    op.create_table(
        "generated_letters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "job_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "parent_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("generated_letters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("letter_type", sa.String(32), nullable=False, server_default="cover_letter"),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("provider", sa.String(48), nullable=False),
        sa.Column("model", sa.String(120), nullable=False, server_default=""),
        sa.Column("language", sa.String(16), nullable=False, server_default="auto"),
        sa.Column("user_instructions", sa.Text, nullable=False, server_default=""),
        sa.Column("recommender_info_json", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("content_text", sa.Text, nullable=False, server_default=""),
        sa.Column("latex_source", sa.Text, nullable=False, server_default=""),
        sa.Column("pdf_path", sa.Text, nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "letter_type IN ('cover_letter', 'recommendation_letter')",
            name="ck_generated_letters_type",
        ),
        sa.UniqueConstraint("job_id", "letter_type", "version", name="uq_generated_letters_job_type_version"),
    )
    op.create_index("ix_generated_letters_job_id", "generated_letters", ["job_id"])

    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(100), primary_key=True),
        sa.Column("value_json", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("app_settings")
    op.drop_table("generated_letters")
    op.drop_table("generated_resumes")
    op.drop_table("knowledge_documents")
    op.drop_table("filter_presets")
    op.drop_table("jobs")
    op.drop_table("scrape_runs")
