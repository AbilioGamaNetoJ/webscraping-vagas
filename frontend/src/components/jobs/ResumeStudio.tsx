import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Code2,
  Download,
  FileText,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { GeneratedResume, Job, LanguageOption, SystemAIStatus } from "@/lib/types";
import { useSaveFeedback } from "@/lib/useSaveFeedback";
import {
  Badge,
  Button,
  OperationProgressBar,
  Select,
  Skeleton,
  Textarea,
  cn,
} from "@/components/ui/primitives";
import { JobKnowledgeSelector } from "@/components/jobs/JobKnowledgeSelector";

interface ResumeStudioProps {
  job: Job;
  aiStatus?: SystemAIStatus;
}

export function ResumeStudio({ job, aiStatus }: ResumeStudioProps) {
  const qc = useQueryClient();
  const { saved: recompileSaved, triggerSaved: triggerRecompileSaved } = useSaveFeedback();
  const { data: resumes = [], isLoading } = useQuery({
    queryKey: ["job-resumes", job.id],
    queryFn: () => api.listResumes(job.id),
  });

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [provider, setProvider] = useState<string>("");
  const [language, setLanguage] = useState<LanguageOption>("auto");
  const [selectedDocIds, setSelectedDocIds] = useState<string[] | null>(null);
  const [initialInstructions, setInitialInstructions] = useState("");
  const [feedbackInstructions, setFeedbackInstructions] = useState("");
  const [viewMode, setViewMode] = useState<"pdf" | "latex">("pdf");
  const [editableTex, setEditableTex] = useState("");
  const [pdfNonce, setPdfNonce] = useState(0);

  useEffect(() => {
    if (aiStatus?.settings.default_provider && !provider) {
      setProvider(aiStatus.settings.default_provider);
    }
  }, [aiStatus, provider]);

  const activeResume: GeneratedResume | undefined =
    resumes.find((r) => r.id === selectedId) || resumes[0];

  useEffect(() => {
    if (activeResume) {
      setEditableTex(activeResume.latex_source);
    }
  }, [activeResume?.id, activeResume?.latex_source]);

  const generateMutation = useMutation({
    mutationFn: () =>
      api.generateResume(job.id, {
        provider: provider || undefined,
        language,
        user_instructions: initialInstructions,
        knowledge_doc_ids: selectedDocIds ?? undefined,
      }),
    onSuccess: (created) => {
      toast.success(`Currículo ATS v${created.version} gerado e compilado em LaTeX.`);
      setSelectedId(created.id);
      setPdfNonce((n) => n + 1);
      qc.invalidateQueries({ queryKey: ["job-resumes", job.id] });
      qc.invalidateQueries({ queryKey: ["jobs"] });
    },
    onError: (err: Error) => toast.error(err.message, { duration: 8000 }),
  });

  const regenerateMutation = useMutation({
    mutationFn: () =>
      api.regenerateResume(job.id, activeResume!.id, {
        provider: provider || undefined,
        language,
        user_instructions: feedbackInstructions,
        knowledge_doc_ids: selectedDocIds ?? undefined,
      }),
    onSuccess: (created) => {
      toast.success(`Nova versão v${created.version} gerada com suas correções.`);
      setSelectedId(created.id);
      setFeedbackInstructions("");
      setPdfNonce((n) => n + 1);
      qc.invalidateQueries({ queryKey: ["job-resumes", job.id] });
      qc.invalidateQueries({ queryKey: ["jobs"] });
    },
    onError: (err: Error) => toast.error(err.message, { duration: 8000 }),
  });

  const recompileMutation = useMutation({
    mutationFn: () => api.recompileResume(activeResume!.id, editableTex),
    onSuccess: (updated) => {
      triggerRecompileSaved();
      toast.success(`PDF recompilado (${updated.page_count} pág.).`);
      setPdfNonce((n) => n + 1);
      setViewMode("pdf");
      qc.invalidateQueries({ queryKey: ["job-resumes", job.id] });
    },
    onError: (err: Error) => toast.error(err.message, { duration: 9000 }),
  });

  const busy = generateMutation.isPending || regenerateMutation.isPending;

  return (
    <div className="space-y-5 animate-page-enter">
      {/* Generation controls bar */}
      <div className="rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-canvas)]/80 p-4 space-y-3">
        <div className="flex flex-wrap items-end gap-3">
          <div className="min-w-[200px] flex-1">
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Provedor de IA
            </label>
            <Select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="w-full"
            >
              {(aiStatus?.providers || []).map((p) => (
                <option key={p.id} value={p.id} disabled={!p.available}>
                  {p.label} {!p.available ? "(indisponível)" : ""}
                </option>
              ))}
            </Select>
          </div>

          <div className="w-36">
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Idioma
            </label>
            <Select
              value={language}
              onChange={(e) => setLanguage(e.target.value as LanguageOption)}
              className="w-full"
            >
              <option value="auto">Automático</option>
              <option value="pt-BR">Português (BR)</option>
              <option value="en">English</option>
            </Select>
          </div>

          <Button
            variant="primary"
            disabled={busy || !aiStatus?.latex.available}
            loading={generateMutation.isPending}
            loadingLabel="Gerando ATS LaTeX..."
            onClick={() => generateMutation.mutate()}
          >
            <Sparkles className="h-4 w-4" strokeWidth={1.85} />
            {resumes.length > 0 ? "Gerar Nova Versão" : "Gerar Currículo ATS (PDF)"}
          </Button>
        </div>

        <JobKnowledgeSelector
          jobId={job.id}
          language={language}
          selectedDocIds={selectedDocIds}
          onChangeSelectedDocIds={setSelectedDocIds}
        />

        <div>
          <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
            Instruções iniciais opcionais (ex.: destacar projetos backend, focar em Python/FastAPI)
          </label>
          <Textarea
            rows={2}
            value={initialInstructions}
            onChange={(e) => setInitialInstructions(e.target.value)}
            placeholder="Opcional: orientações específicas para esta vaga antes de gerar..."
          />
        </div>

        {!job.description.trim() && (
          <div className="flex items-center gap-2 rounded-xl border border-[var(--signal-warn-border)] bg-[var(--signal-warn-soft)] px-3 py-2 text-xs text-[var(--signal-warn-ink)]">
            <AlertTriangle className="h-3.5 w-3.5 shrink-0" strokeWidth={1.85} />
            <span>
              Esta vaga ainda não tem descrição completa. Extraia ou cole na aba Descrição para uma otimização ATS mais precisa.
            </span>
          </div>
        )}
      </div>

      <OperationProgressBar
        active={generateMutation.isPending || regenerateMutation.isPending || recompileMutation.isPending}
        label={
          recompileMutation.isPending
            ? "Salvando .tex e recompilando PDF no servidor LaTeX..."
            : regenerateMutation.isPending
              ? "Aplicando suas instruções e compilando nova versão do currículo..."
              : "Gerando currículo ATS otimizado e compilando PDF em LaTeX..."
        }
      />

      {/* Generated resume viewer + feedback loop */}
      {isLoading ? (
        <div className="space-y-3 py-2">
          <div className="flex gap-2">
            <Skeleton className="h-7 w-12 rounded-lg" />
            <Skeleton className="h-6 w-20 rounded-full" />
            <Skeleton className="h-6 w-28 rounded-full" />
          </div>
          <Skeleton className="h-96 w-full rounded-2xl" />
        </div>
      ) : activeResume ? (
        <div className="space-y-4">
          {/* Version selector & actions */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-hairline)] pb-3">
            <div className="flex flex-wrap items-center gap-1.5">
              {resumes.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => setSelectedId(r.id)}
                  className={cn(
                    "chip-interactive rounded-lg border px-2.5 py-1 font-mono-data text-xs cursor-pointer",
                    r.id === activeResume.id
                      ? "border-[var(--accent-primary)] bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] font-semibold"
                      : "border-[var(--border-hairline)] bg-[var(--bg-surface)] text-[var(--ink-secondary)] hover:text-[var(--ink-primary)]"
                  )}
                >
                  v{r.version}
                </button>
              ))}
              <Badge tone={activeResume.page_count === 1 ? "success" : "warn"} className="font-mono-data">
                {activeResume.page_count} pág.
              </Badge>
              <Badge tone={activeResume.ats_text_valid ? "success" : "danger"}>
                {activeResume.ats_text_valid ? (
                  <CheckCircle2 className="h-3 w-3" />
                ) : (
                  <AlertTriangle className="h-3 w-3" />
                )}
                {activeResume.ats_text_valid ? "ATS legível" : "Verificar ATS"}
              </Badge>
              <Badge tone="neutral" className="font-mono-data">
                {activeResume.language} · {activeResume.provider}
              </Badge>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              <Button
                size="sm"
                variant={viewMode === "pdf" ? "primary" : "secondary"}
                onClick={() => setViewMode("pdf")}
              >
                <FileText className="h-3.5 w-3.5" strokeWidth={1.75} />
                Preview PDF
              </Button>
              <Button
                size="sm"
                variant={viewMode === "latex" ? "primary" : "secondary"}
                onClick={() => setViewMode("latex")}
              >
                <Code2 className="h-3.5 w-3.5" strokeWidth={1.75} />
                LaTeX (.tex)
              </Button>
              <a
                href={`/api/resumes/${activeResume.id}/pdf?download=true`}
                download="abiliogama_curriculo.pdf"
                className="btn-tactile btn-lift inline-flex h-8 items-center gap-1.5 rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-xs font-medium text-[var(--ink-primary)] hover:border-[var(--accent-soft-border)] hover:bg-[var(--bg-hover)]"
              >
                <Download className="h-3.5 w-3.5" strokeWidth={1.75} />
                PDF
              </a>
              <a
                href={`/api/resumes/${activeResume.id}/tex`}
                download="abiliogama_curriculo.tex"
                className="btn-tactile btn-lift inline-flex h-8 items-center gap-1.5 rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-xs font-medium text-[var(--ink-primary)] hover:border-[var(--accent-soft-border)] hover:bg-[var(--bg-hover)]"
              >
                <Download className="h-3.5 w-3.5" strokeWidth={1.75} />
                .tex
              </a>
            </div>
          </div>

          {/* ATS notes summary */}
          {(activeResume.ai_notes_json?.matched_keywords?.length ||
            activeResume.ai_notes_json?.missing_requirements?.length ||
            activeResume.ai_notes_json?.tailoring_summary) && (
            <div className="rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-canvas)]/70 p-4 text-xs space-y-2.5">
              {activeResume.ai_notes_json.tailoring_summary && (
                <p className="text-[var(--ink-primary)] leading-relaxed">
                  <strong>Adaptação aplicada:</strong> {activeResume.ai_notes_json.tailoring_summary}
                </p>
              )}
              {activeResume.ai_notes_json.matched_keywords &&
                activeResume.ai_notes_json.matched_keywords.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="font-medium text-[var(--ink-secondary)] mr-1">Keywords ATS:</span>
                    {activeResume.ai_notes_json.matched_keywords.map((kw) => (
                      <Badge key={kw} tone="accent">
                        {kw}
                      </Badge>
                    ))}
                  </div>
                )}
              {activeResume.ai_notes_json.missing_requirements &&
                activeResume.ai_notes_json.missing_requirements.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="font-medium text-[var(--signal-warn-ink)] mr-1">
                      Requisitos fora da base (não inventados):
                    </span>
                    {activeResume.ai_notes_json.missing_requirements.map((req) => (
                      <Badge key={req} tone="warn">
                        {req}
                      </Badge>
                    ))}
                  </div>
                )}
            </div>
          )}

          {/* PDF Preview or Editable LaTeX Source */}
          {viewMode === "pdf" ? (
            <div className="overflow-hidden rounded-2xl border border-[var(--border-strong)] bg-[var(--bg-subtle)] shadow-[var(--shadow-sm)]">
              <iframe
                key={`${activeResume.id}-${pdfNonce}`}
                src={`/api/resumes/${activeResume.id}/pdf?v=${pdfNonce}`}
                title={`Currículo ATS v${activeResume.version}`}
                className="h-[620px] w-full bg-white"
              />
            </div>
          ) : (
            <div className="space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs text-[var(--ink-secondary)]">
                  Edite o código LaTeX abaixo e recompile o PDF diretamente sem gastar chamada de IA.
                </span>
                <Button
                  size="sm"
                  variant="primary"
                  loading={recompileMutation.isPending}
                  loadingLabel="Compilando..."
                  saved={recompileSaved}
                  savedLabel="Compilado!"
                  onClick={() => recompileMutation.mutate()}
                >
                  <RefreshCw className="h-3.5 w-3.5" strokeWidth={1.75} />
                  Recompilar PDF
                </Button>
              </div>
              <Textarea
                rows={22}
                value={editableTex}
                onChange={(e) => setEditableTex(e.target.value)}
                className="font-mono-data text-xs"
              />
            </div>
          )}

          {/* Iterative feedback / Regenerate box */}
          <div className="rounded-2xl border border-[var(--signal-warn-border)] bg-[var(--signal-warn-soft)] p-4 space-y-3">
            <div className="text-xs font-semibold text-[var(--signal-warn-ink)]">
              Algo ficou errado na preparação da v{activeResume.version}? Peça para refazer com suas instruções
            </div>
            <Textarea
              rows={3}
              value={feedbackInstructions}
              onChange={(e) => setFeedbackInstructions(e.target.value)}
              placeholder="Ex.: Ficou com 2 páginas, enxugue os bullets da escola para caber em 1 página; destaque mais Codex CRM e PostgreSQL; remova menção a Astro."
              className="bg-[var(--bg-surface)]"
            />
            <div className="flex justify-end">
              <Button
                variant="warn"
                disabled={feedbackInstructions.trim().length < 3 || busy}
                loading={regenerateMutation.isPending}
                loadingLabel="Refazendo currículo..."
                onClick={() => regenerateMutation.mutate()}
              >
                <RefreshCw className="h-4 w-4" strokeWidth={1.75} />
                Refazer Currículo (gerar v{resumes[0].version + 1})
              </Button>
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-[var(--border-strong)] bg-[var(--bg-canvas)]/40 px-6 py-12 text-center">
          <p className="text-sm font-semibold text-[var(--ink-primary)]">
            Nenhum currículo gerado para esta vaga ainda.
          </p>
          <p className="mt-1 text-xs text-[var(--ink-secondary)]">
            Clique em &ldquo;Gerar Currículo ATS (PDF)&rdquo; acima para criar uma versão em LaTeX otimizada para os requisitos desta vaga.
          </p>
        </div>
      )}
    </div>
  );
}
