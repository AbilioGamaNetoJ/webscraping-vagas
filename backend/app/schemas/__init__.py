"""Pydantic v2 schemas for API requests/responses and AI structured outputs."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

JobStatus = Literal["nova", "salva", "candidatada", "entrevista", "descartada"]
LetterType = Literal["cover_letter", "recommendation_letter"]
LanguageOption = Literal["auto", "pt-BR", "en"]
SourceName = Literal["LinkedIn", "Vagas.com.br", "Glassdoor", "Catho", "Indeed", "Sólides"]


# ---------- Scraping & Filters ----------

class ScrapeFilters(BaseModel):
    sources: list[SourceName] = Field(
        default_factory=lambda: ["LinkedIn", "Sólides", "Vagas.com.br", "Catho", "Indeed"]
    )
    keywords: list[str] = Field(
        default_factory=lambda: [
            "desenvolvedor full stack",
            "desenvolvedor frontend",
            "desenvolvedor backend",
        ]
    )
    location: str = "Florianópolis, SC"
    max_pages: int = Field(default=2, ge=1, le=5)
    include_home_office: bool = True
    apply_relevance_filter: bool = True
    relevant_terms: list[str] = Field(default_factory=list)
    excluded_terms: list[str] = Field(default_factory=list)
    accepted_levels: list[str] = Field(
        default_factory=lambda: ["Júnior", "Pleno", "Não especificado"]
    )
    accepted_modalities: list[str] = Field(
        default_factory=lambda: ["Remota", "Híbrida", "Presencial"]
    )
    restrict_onsite_to_location: bool = True
    location_terms: list[str] = Field(
        default_factory=lambda: ["florianópolis", "florianopolis", "floripa"]
    )


class ScrapeStartRequest(BaseModel):
    filters: ScrapeFilters = Field(default_factory=ScrapeFilters)


class ScrapeRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: str
    filters_json: dict
    total_found: int
    total_after_filters: int
    total_new_saved: int
    source_stats_json: dict
    logs_text: str
    error_message: str | None
    started_at: datetime
    finished_at: datetime | None


class FilterPresetCreate(BaseModel):
    name: str = Field(min_length=2, max_length=140)
    is_default: bool = False
    filters: ScrapeFilters


class FilterPresetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    is_default: bool
    filters_json: dict
    created_at: datetime
    updated_at: datetime


# ---------- Jobs ----------

class JobCreateManual(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    company: str = Field(default="N/A", max_length=200)
    location: str = Field(default="Remota", max_length=200)
    modality: str = Field(default="Remota", max_length=32)
    level: str = Field(default="Não especificado", max_length=48)
    source: str = Field(default="Manual", max_length=48)
    link: str = ""
    description: str = ""
    notes: str = ""


class JobUpdate(BaseModel):
    status: JobStatus | None = None
    notes: str | None = None
    description: str | None = None
    level: str | None = None
    modality: str | None = None
    location: str | None = None


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    company: str
    location: str
    modality: str
    level: str
    source: str
    published_at_raw: str
    link: str
    description: str
    description_source: str
    description_fetched_at: datetime | None
    status: str
    notes: str
    scrape_run_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    resume_count: int = 0
    letter_count: int = 0


class JobListResponse(BaseModel):
    items: list[JobOut]
    total: int
    counts: dict[str, int]


# ---------- Knowledge Base ----------

class KnowledgeDocCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    doc_type: str = Field(default="other", max_length=48)
    content_text: str = ""
    is_active: bool = True
    sort_order: int = 50


class KnowledgeDocUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    doc_type: str | None = Field(default=None, max_length=48)
    content_text: str | None = None
    is_active: bool | None = None
    sort_order: int | None = None


class KnowledgeDocOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str | None
    title: str
    doc_type: str
    content_text: str
    original_filename: str | None
    mime_type: str | None
    is_active: bool
    sort_order: int
    created_at: datetime
    updated_at: datetime


class KnowledgeRecommendationItem(BaseModel):
    id: uuid.UUID
    title: str
    doc_type: str
    is_active: bool
    recommended: bool
    chars: int


class KnowledgeRecommendationOut(BaseModel):
    detected_profile: Literal["dev", "teaching"]
    detected_language: Literal["pt-BR", "en"]
    reason: str
    recommended_doc_ids: list[uuid.UUID]
    documents: list[KnowledgeRecommendationItem]


# ---------- AI Structured Resume Output (ATS LaTeX) ----------

class ResumeContact(BaseModel):
    location: str
    phone: str
    email: str
    linkedin_label: str = ""
    linkedin_url: str = ""
    github_label: str = ""
    github_url: str = ""
    portfolio_label: str = ""
    portfolio_url: str = ""


class ResumeExperienceItem(BaseModel):
    role: str
    company: str
    location: str
    period: str
    bullets: list[str] = Field(default_factory=list)


class ResumeProjectItem(BaseModel):
    name: str
    url_label: str = ""
    url: str = ""
    repo_label: str = ""
    repo_url: str = ""
    subtitle: str = ""
    description: str = ""
    bullets: list[str] = Field(default_factory=list)


class ResumeEducationItem(BaseModel):
    degree: str
    institution: str
    period: str


class ResumeSkillGroup(BaseModel):
    category: str
    items: list[str]


class ResumeAINotes(BaseModel):
    matched_keywords: list[str] = Field(default_factory=list)
    missing_requirements: list[str] = Field(default_factory=list)
    lacunas: list[str] = Field(default_factory=list)
    tailoring_summary: str = ""


class ResumeContent(BaseModel):
    language: Literal["pt-BR", "en"] = "pt-BR"
    full_name: str
    headline: str
    contact: ResumeContact
    summary: str
    experiences: list[ResumeExperienceItem] = Field(default_factory=list)
    production_projects: list[ResumeProjectItem] = Field(default_factory=list)
    technical_projects: list[ResumeProjectItem] = Field(default_factory=list)
    education: list[ResumeEducationItem] = Field(default_factory=list)
    skill_groups: list[ResumeSkillGroup] = Field(default_factory=list)
    languages_line: str = ""
    ai_notes: ResumeAINotes = Field(default_factory=ResumeAINotes)


class ResumeGenerateRequest(BaseModel):
    provider: str | None = None
    model: str | None = None
    language: LanguageOption = "auto"
    user_instructions: str = ""
    knowledge_doc_ids: list[uuid.UUID] | None = None


class ResumeRegenerateRequest(BaseModel):
    provider: str | None = None
    model: str | None = None
    language: LanguageOption = "auto"
    user_instructions: str = Field(min_length=3)
    knowledge_doc_ids: list[uuid.UUID] | None = None


class ResumeRecompileRequest(BaseModel):
    latex_source: str = Field(min_length=20)


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    parent_id: uuid.UUID | None
    version: int
    provider: str
    model: str
    language: str
    user_instructions: str
    content_json: dict
    ai_notes_json: dict
    latex_source: str
    page_count: int
    ats_text_valid: bool
    created_at: datetime


# ---------- Letters (Cover Letter & Recommendation Letter) ----------

class RecommenderInfo(BaseModel):
    name: str = ""
    role: str = ""
    organization: str = ""
    relationship: str = ""
    contact: str = ""


class LetterStructuredOutput(BaseModel):
    language: Literal["pt-BR", "en"] = "pt-BR"
    title: str
    salutation: str
    paragraphs: list[str]
    closing: str
    signature_name: str
    signature_subtitle: str = ""
    lacunas: list[str] = Field(default_factory=list)


class LetterGenerateRequest(BaseModel):
    letter_type: LetterType = "cover_letter"
    provider: str | None = None
    model: str | None = None
    language: LanguageOption = "auto"
    user_instructions: str = ""
    recommender_info: RecommenderInfo = Field(default_factory=RecommenderInfo)
    knowledge_doc_ids: list[uuid.UUID] | None = None


class LetterRegenerateRequest(BaseModel):
    provider: str | None = None
    model: str | None = None
    language: LanguageOption = "auto"
    user_instructions: str = Field(min_length=3)
    recommender_info: RecommenderInfo | None = None
    knowledge_doc_ids: list[uuid.UUID] | None = None


class LetterUpdateRequest(BaseModel):
    content_text: str = Field(min_length=10)


class LetterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    parent_id: uuid.UUID | None
    letter_type: str
    version: int
    provider: str
    model: str
    language: str
    user_instructions: str
    recommender_info_json: dict
    content_text: str
    latex_source: str
    created_at: datetime


# ---------- AI Provider & Settings ----------

class AIProviderStatus(BaseModel):
    id: str
    label: str
    kind: Literal["cli_subscription", "api_key"]
    available: bool
    detail: str
    default_model: str = ""


class AISettingsPayload(BaseModel):
    default_provider: str = "claude_cli"
    default_claude_model: str = "opus"
    default_claude_effort: str = "high"
    default_codex_model: str = "gpt-6.1-terra"
    default_codex_effort: str = "xhigh"


class AITestRequest(BaseModel):
    provider: str
    model: str | None = None
