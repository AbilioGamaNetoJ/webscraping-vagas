import type {
  AISettings,
  FilterPreset,
  GeneratedLetter,
  GeneratedResume,
  Job,
  JobListResponse,
  JobStatus,
  KnowledgeContextPreview,
  KnowledgeDocument,
  KnowledgeRecommendation,
  LanguageOption,
  LetterType,
  RecommenderInfo,
  ScrapeFilters,
  ScrapeRun,
  SystemAIStatus,
} from "./types";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let message = `Erro HTTP ${res.status}`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") {
        message = data.detail;
      } else if (data.detail?.message) {
        message = data.detail.log
          ? `${data.detail.message}\n\n${data.detail.log}`
          : data.detail.message;
      }
    } catch {
      // ignore non-JSON body
    }
    throw new Error(message);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

const jsonHeaders = { "Content-Type": "application/json" };

export const api = {
  // Jobs
  listJobs(params: Record<string, string | boolean | undefined>) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") qs.set(k, String(v));
    });
    return request<JobListResponse>(`/api/jobs?${qs.toString()}`);
  },
  getJob(jobId: string) {
    return request<Job>(`/api/jobs/${jobId}`);
  },
  createManualJob(payload: {
    title: string;
    company: string;
    location: string;
    modality: string;
    level: string;
    link: string;
    description: string;
    notes: string;
  }) {
    return request<Job>("/api/jobs", {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify(payload),
    });
  },
  updateJob(
    jobId: string,
    payload: Partial<{ status: JobStatus; notes: string; description: string; level: string; modality: string }>
  ) {
    return request<Job>(`/api/jobs/${jobId}`, {
      method: "PATCH",
      headers: jsonHeaders,
      body: JSON.stringify(payload),
    });
  },
  deleteJob(jobId: string) {
    return request<void>(`/api/jobs/${jobId}`, { method: "DELETE" });
  },
  fetchJobDescription(jobId: string) {
    return request<{ ok: boolean; message: string; description: string; description_source: string }>(
      `/api/jobs/${jobId}/fetch-description`,
      { method: "POST" }
    );
  },

  // Scrapes & Presets
  getDefaultFilters() {
    return request<ScrapeFilters>("/api/scrapes/default-filters");
  },
  listScrapes() {
    return request<ScrapeRun[]>("/api/scrapes");
  },
  getActiveScrape() {
    return request<{ active_run_id: string | null }>("/api/scrapes/active");
  },
  startScrape(filters: ScrapeFilters) {
    return request<ScrapeRun>("/api/scrapes", {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify({ filters }),
    });
  },
  cancelScrape(runId: string) {
    return request<{ ok: boolean }>(`/api/scrapes/${runId}/cancel`, { method: "POST" });
  },
  listPresets() {
    return request<FilterPreset[]>("/api/presets");
  },
  createPreset(name: string, filters: ScrapeFilters, isDefault = false) {
    return request<FilterPreset>("/api/presets", {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify({ name, filters, is_default: isDefault }),
    });
  },
  deletePreset(presetId: string) {
    return request<void>(`/api/presets/${presetId}`, { method: "DELETE" });
  },

  // Knowledge Base
  listKnowledge() {
    return request<KnowledgeDocument[]>("/api/knowledge");
  },
  previewContext() {
    return request<KnowledgeContextPreview>("/api/knowledge/context-preview");
  },
  recommendKnowledgeForJob(jobId: string, language: LanguageOption = "auto") {
    return request<KnowledgeRecommendation>(
      `/api/knowledge/recommend/${jobId}?language=${encodeURIComponent(language)}`
    );
  },
  createKnowledgeDoc(payload: { title: string; doc_type: string; content_text: string; is_active: boolean }) {
    return request<KnowledgeDocument>("/api/knowledge", {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify(payload),
    });
  },
  uploadKnowledgeFile(file: File, title?: string, docType = "resume_upload", isActive = true) {
    const fd = new FormData();
    fd.append("file", file);
    if (title) fd.append("title", title);
    fd.append("doc_type", docType);
    fd.append("is_active", String(isActive));
    return request<KnowledgeDocument>("/api/knowledge/upload", {
      method: "POST",
      body: fd,
    });
  },
  updateKnowledgeDoc(
    docId: string,
    payload: Partial<{ title: string; doc_type: string; content_text: string; is_active: boolean }>
  ) {
    return request<KnowledgeDocument>(`/api/knowledge/${docId}`, {
      method: "PATCH",
      headers: jsonHeaders,
      body: JSON.stringify(payload),
    });
  },
  deleteKnowledgeDoc(docId: string) {
    return request<void>(`/api/knowledge/${docId}`, { method: "DELETE" });
  },

  // Resumes (ATS LaTeX)
  listResumes(jobId: string) {
    return request<GeneratedResume[]>(`/api/jobs/${jobId}/resumes`);
  },
  generateResume(
    jobId: string,
    payload: {
      provider?: string;
      model?: string;
      language: LanguageOption;
      user_instructions: string;
      knowledge_doc_ids?: string[];
    }
  ) {
    return request<GeneratedResume>(`/api/jobs/${jobId}/resumes/generate`, {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify(payload),
    });
  },
  regenerateResume(
    jobId: string,
    resumeId: string,
    payload: {
      provider?: string;
      model?: string;
      language: LanguageOption;
      user_instructions: string;
      knowledge_doc_ids?: string[];
    }
  ) {
    return request<GeneratedResume>(`/api/jobs/${jobId}/resumes/${resumeId}/regenerate`, {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify(payload),
    });
  },
  recompileResume(resumeId: string, latexSource: string) {
    return request<GeneratedResume>(`/api/resumes/${resumeId}/recompile`, {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify({ latex_source: latexSource }),
    });
  },

  // Letters
  listLetters(jobId: string) {
    return request<GeneratedLetter[]>(`/api/jobs/${jobId}/letters`);
  },
  generateLetter(
    jobId: string,
    payload: {
      letter_type: LetterType;
      provider?: string;
      model?: string;
      language: LanguageOption;
      user_instructions: string;
      recommender_info: RecommenderInfo;
      knowledge_doc_ids?: string[];
    }
  ) {
    return request<GeneratedLetter>(`/api/jobs/${jobId}/letters/generate`, {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify(payload),
    });
  },
  regenerateLetter(
    jobId: string,
    letterId: string,
    payload: {
      provider?: string;
      model?: string;
      language: LanguageOption;
      user_instructions: string;
      recommender_info?: RecommenderInfo;
      knowledge_doc_ids?: string[];
    }
  ) {
    return request<GeneratedLetter>(`/api/jobs/${jobId}/letters/${letterId}/regenerate`, {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify(payload),
    });
  },
  updateLetter(letterId: string, contentText: string) {
    return request<GeneratedLetter>(`/api/letters/${letterId}`, {
      method: "PATCH",
      headers: jsonHeaders,
      body: JSON.stringify({ content_text: contentText }),
    });
  },

  // AI & System
  getAIStatus() {
    return request<SystemAIStatus>("/api/ai/status");
  },
  saveAISettings(payload: AISettings) {
    return request<AISettings>("/api/ai/settings", {
      method: "PUT",
      headers: jsonHeaders,
      body: JSON.stringify(payload),
    });
  },
  testAIProvider(provider: string, model?: string) {
    return request<{ ok: boolean; provider: string; model: string; result: { message?: string } }>(
      "/api/ai/test",
      {
        method: "POST",
        headers: jsonHeaders,
        body: JSON.stringify({ provider, model }),
      }
    );
  },
};
