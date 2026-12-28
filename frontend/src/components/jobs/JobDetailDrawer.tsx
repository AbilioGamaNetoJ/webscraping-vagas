import React, { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  ExternalLink,
  FileText,
  Globe,
  Mail,
  Save,
  ScrollText,
  Trash2,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { Job, JobStatus, SystemAIStatus } from "@/lib/types";
import { useSaveFeedback } from "@/lib/useSaveFeedback";
import {
  Badge,
  Button,
  Drawer,
  OperationProgressBar,
  Select,
  Textarea,
  cn,
} from "@/components/ui/primitives";
import { ResumeStudio } from "@/components/jobs/ResumeStudio";
import { LetterStudio } from "@/components/letters/LetterStudio";

export type StudioTab = "description" | "resume" | "letter";

interface JobDetailDrawerProps {
  job: Job | null;
  initialTab: StudioTab;
  aiStatus?: SystemAIStatus;
  onClose: () => void;
  onJobUpdated: (job: Job) => void;
  onJobDeleted: () => void;
}

export function JobDetailDrawer({
  job,
  initialTab,
  aiStatus,
  onClose,
  onJobUpdated,
  onJobDeleted,
}: JobDetailDrawerProps) {
  const qc = useQueryClient();
  const { saved, triggerSaved } = useSaveFeedback();
  const [tab, setTab] = useState<StudioTab>(initialTab);
  const [description, setDescription] = useState("");
  const [notes, setNotes] = useState("");
  const [status, setStatus] = useState<JobStatus>("nova");

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab, job?.id]);

  useEffect(() => {
    if (job) {
      setDescription(job.description || "");
      setNotes(job.notes || "");
      setStatus(job.status);
    }
  }, [job]);

  const updateMutation = useMutation({
    mutationFn: (payload: Partial<{ status: JobStatus; notes: string; description: string }>) =>
      api.updateJob(job!.id, payload),
    onSuccess: (updated, variables) => {
      onJobUpdated(updated);
      if (variables.description !== undefined || variables.notes !== undefined) {
        triggerSaved();
      }
      qc.invalidateQueries({ queryKey: ["jobs"] });
      toast.success("Vaga atualizada.");
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const fetchDescMutation = useMutation({
    mutationFn: () => api.fetchJobDescription(job!.id),
    onSuccess: (res) => {
      if (res.ok) {
        setDescription(res.description);
        toast.success(res.message);
        qc.invalidateQueries({ queryKey: ["jobs"] });
      } else {
        toast.warning(res.message);
      }
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.deleteJob(job!.id),
    onSuccess: () => {
      toast.success("Vaga removida do banco.");
      qc.invalidateQueries({ queryKey: ["jobs"] });
      onJobDeleted();
    },
  });

  if (!job) return null;

  return (
    <Drawer open={Boolean(job)} onClose={onClose} ariaLabel={`Detalhes da vaga ${job.title}`}>
      {/* Header */}
      <div className="border-b border-[var(--border-hairline)] px-6 py-4">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <h2 className="font-display text-xl font-bold tracking-[-0.02em] text-[var(--ink-primary)] leading-snug">
              {job.title}
            </h2>
            <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-[var(--ink-secondary)]">
              <span className="font-semibold text-[var(--ink-primary)]">{job.company}</span>
              <span>·</span>
              <span>{job.location}</span>
              <Badge tone="neutral">{job.source}</Badge>
              <Badge tone={job.modality === "Remota" ? "accent" : "outline"}>{job.modality}</Badge>
              <Badge tone="outline">{job.level}</Badge>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <Select
              value={status}
              onChange={(e) => {
                const next = e.target.value as JobStatus;
                setStatus(next);
                updateMutation.mutate({ status: next });
              }}
              aria-label="Status da candidatura"
              className="h-8 rounded-lg text-xs"
            >
              <option value="nova">Nova</option>
              <option value="salva">Salva</option>
              <option value="candidatada">Candidatada</option>
              <option value="entrevista">Entrevista</option>
              <option value="descartada">Descartada</option>
            </Select>

            {job.link && (
              <a
                href={job.link}
                target="_blank"
                rel="noreferrer"
                className="btn-tactile btn-lift inline-flex h-8 items-center gap-1 rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 text-xs font-medium text-[var(--ink-primary)] hover:border-[var(--accent-soft-border)] hover:bg-[var(--bg-hover)]"
              >
                Abrir vaga
                <ExternalLink className="h-3.5 w-3.5" strokeWidth={1.75} />
              </a>
            )}

            <button
              type="button"
              onClick={onClose}
              aria-label="Fechar painel"
              className="btn-tactile rounded-xl p-1.5 text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)] cursor-pointer"
            >
              <X className="h-4 w-4" strokeWidth={1.75} />
            </button>
          </div>
        </div>

        {/* Studio tabs */}
        <div className="mt-4 flex flex-wrap items-center gap-1.5 border-t border-[var(--border-hairline)] pt-3">
          <button
            type="button"
            onClick={() => setTab("description")}
            className={cn(
              "btn-tactile inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-medium cursor-pointer",
              tab === "description"
                ? "bg-[var(--accent-primary)] text-[var(--ink-on-accent)] shadow-[var(--shadow-xs)]"
                : "text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)]"
            )}
          >
            <ScrollText className="h-3.5 w-3.5" strokeWidth={1.85} />
            Descrição &amp; Notas
          </button>
          <button
            type="button"
            onClick={() => setTab("resume")}
            className={cn(
              "btn-tactile inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-medium cursor-pointer",
              tab === "resume"
                ? "bg-[var(--accent-primary)] text-[var(--ink-on-accent)] shadow-[var(--shadow-xs)]"
                : "text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)]"
            )}
          >
            <FileText className="h-3.5 w-3.5" strokeWidth={1.85} />
            Currículo ATS (LaTeX/PDF)
            {job.resume_count > 0 && (
              <span
                className={cn(
                  "ml-1 rounded-full px-1.5 py-0.5 font-mono-data text-[10px]",
                  tab === "resume"
                    ? "bg-white/20 text-white"
                    : "bg-[var(--accent-soft)] text-[var(--accent-soft-ink)]"
                )}
              >
                {job.resume_count}
              </span>
            )}
          </button>
          <button
            type="button"
            onClick={() => setTab("letter")}
            className={cn(
              "btn-tactile inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-medium cursor-pointer",
              tab === "letter"
                ? "bg-[var(--accent-primary)] text-[var(--ink-on-accent)] shadow-[var(--shadow-xs)]"
                : "text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)]"
            )}
          >
            <Mail className="h-3.5 w-3.5" strokeWidth={1.85} />
            Cartas (Apresentação / Recomendação)
            {job.letter_count > 0 && (
              <span
                className={cn(
                  "ml-1 rounded-full px-1.5 py-0.5 font-mono-data text-[10px]",
                  tab === "letter"
                    ? "bg-white/20 text-white"
                    : "bg-[var(--accent-soft)] text-[var(--accent-soft-ink)]"
                )}
              >
                {job.letter_count}
              </span>
            )}
          </button>
        </div>
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto px-6 py-5">
        {tab === "description" && (
          <div className="space-y-4 animate-page-enter">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold text-[var(--ink-primary)]">
                  Descrição completa da vaga
                </span>
                <Badge tone={description.trim() ? "accent" : "warn"}>
                  {job.description_source === "scraped"
                    ? "Extraída automaticamente"
                    : job.description_source === "manual"
                      ? "Editada manualmente"
                      : "Ainda não carregada"}
                </Badge>
              </div>
              <div className="flex items-center gap-2">
                {job.link && (
                  <Button
                    size="sm"
                    variant="secondary"
                    loading={fetchDescMutation.isPending}
                    loadingLabel="Extraindo..."
                    onClick={() => fetchDescMutation.mutate()}
                  >
                    <Globe className="h-3.5 w-3.5" strokeWidth={1.75} />
                    Extrair da página
                  </Button>
                )}
                <Button
                  size="sm"
                  variant="primary"
                  loading={updateMutation.isPending}
                  loadingLabel="Salvando..."
                  saved={saved}
                  savedLabel="Salvo!"
                  onClick={() => updateMutation.mutate({ description, notes })}
                >
                  <Save className="h-3.5 w-3.5" strokeWidth={1.75} />
                  Salvar
                </Button>
              </div>
            </div>

            <OperationProgressBar
              active={fetchDescMutation.isPending || updateMutation.isPending}
              label={
                fetchDescMutation.isPending
                  ? "Extraindo descrição diretamente da página da vaga..."
                  : "Salvando descrição e anotações..."
              }
            />

            <Textarea
              rows={14}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Clique em 'Extrair da página' ou cole aqui a descrição completa da vaga para gerar currículos e cartas mais precisos..."
            />

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-[var(--ink-primary)]">
                Anotações pessoais
              </label>
              <Textarea
                rows={4}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Recrutador, pretensão informada, feedback de entrevista..."
              />
            </div>

            <div className="flex justify-between border-t border-[var(--border-hairline)] pt-4">
              <Button
                size="sm"
                variant="danger"
                loading={deleteMutation.isPending}
                loadingLabel="Excluindo..."
                onClick={() => {
                  if (
                    window.confirm("Remover esta vaga e todos os currículos/cartas associados?")
                  ) {
                    deleteMutation.mutate();
                  }
                }}
              >
                <Trash2 className="h-3.5 w-3.5" strokeWidth={1.75} />
                Excluir vaga
              </Button>
              <Button size="sm" variant="primary" onClick={() => setTab("resume")}>
                Ir para Currículo ATS →
              </Button>
            </div>
          </div>
        )}

        {tab === "resume" && <ResumeStudio job={job} aiStatus={aiStatus} />}
        {tab === "letter" && <LetterStudio job={job} aiStatus={aiStatus} />}
      </div>
    </Drawer>
  );
}
