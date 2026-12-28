export type JobStatus = "nova" | "salva" | "candidatada" | "entrevista" | "descartada";
export type LetterType = "cover_letter" | "recommendation_letter";
export type LanguageOption = "auto" | "pt-BR" | "en";
export type SourceName = "LinkedIn" | "Vagas.com.br" | "Glassdoor" | "Catho" | "Indeed" | "Sólides";

export interface ScrapeFilters {
  sources: SourceName[];
  keywords: string[];
  location: string;
  max_pages: number;
  include_home_office: boolean;
  apply_relevance_filter: boolean;
  relevant_terms: string[];
  excluded_terms: string[];
  accepted_levels: string[];
  accepted_modalities: string[];
  restrict_onsite_to_location: boolean;
  location_terms: string[];
}

export interface ScrapeRun {
  id: string;
  status: "pending" | "running" | "completed" | "failed" | "cancelled";
  filters_json: ScrapeFilters;
  total_found: number;
  total_after_filters: number;
  total_new_saved: number;
  source_stats_json: Record<string, { found: number; status: string; error?: string }>;
  logs_text: string;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

export interface FilterPreset {
  id: string;
  name: string;
  is_default: boolean;
  filters_json: ScrapeFilters;
  created_at: string;
  updated_at: string;
}

export interface Job {
  id: string;
  title: string;
  company: string;
  location: string;
  modality: string;
  level: string;
  source: string;
  published_at_raw: string;
  link: string;
  description: string;
  description_source: "none" | "scraped" | "manual";
  description_fetched_at: string | null;
  status: JobStatus;
  notes: string;
  scrape_run_id: string | null;
  created_at: string;
  updated_at: string;
  resume_count: number;
  letter_count: number;
}

export interface JobListResponse {
  items: Job[];
  total: number;
  counts: {
    total: number;
    nova: number;
    candidatada: number;
    with_resume: number;
    with_letter: number;
  };
}

export interface KnowledgeDocument {
  id: string;
  slug: string | null;
  title: string;
  doc_type: string;
  content_text: string;
  original_filename: string | null;
  mime_type: string | null;
  is_active: boolean;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeContextPreview {
  rules: string;
  context: string;
  active_documents: string[];
  questionnaire_answered: number;
  questionnaire_total: number;
  total_chars: number;
}

export interface KnowledgeRecommendationItem {
  id: string;
  title: string;
  doc_type: string;
  is_active: boolean;
  recommended: boolean;
  chars: number;
}

export interface KnowledgeRecommendation {
  detected_profile: "dev" | "teaching";
  detected_language: "pt-BR" | "en";
  reason: string;
  recommended_doc_ids: string[];
  documents: KnowledgeRecommendationItem[];
}

export interface ResumeAINotes {
  matched_keywords?: string[];
  missing_requirements?: string[];
  lacunas?: string[];
  tailoring_summary?: string;
}

export interface GeneratedResume {
  id: string;
  job_id: string;
  parent_id: string | null;
  version: number;
  provider: string;
  model: string;
  language: string;
  user_instructions: string;
  content_json: Record<string, unknown>;
  ai_notes_json: ResumeAINotes;
  latex_source: string;
  page_count: number;
  ats_text_valid: boolean;
  created_at: string;
}

export interface RecommenderInfo {
  name: string;
  role: string;
  organization: string;
  relationship: string;
  contact: string;
}

export interface GeneratedLetter {
  id: string;
  job_id: string;
  parent_id: string | null;
  letter_type: LetterType;
  version: number;
  provider: string;
  model: string;
  language: string;
  user_instructions: string;
  recommender_info_json: RecommenderInfo;
  content_text: string;
  latex_source: string;
  created_at: string;
}

export interface AIProviderStatus {
  id: string;
  label: string;
  kind: "cli_subscription" | "api_key";
  available: boolean;
  detail: string;
  default_model: string;
}

export interface AISettings {
  default_provider: string;
  default_claude_model: string;
  default_claude_effort: string;
  default_codex_model: string;
  default_codex_effort: string;
}

export interface SystemAIStatus {
  providers: AIProviderStatus[];
  settings: AISettings;
  latex: {
    available: boolean;
    detail: string;
  };
}
