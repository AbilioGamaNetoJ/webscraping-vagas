import React, { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  ExternalLink,
  FileText,
  Globe,
  Loader2,
  Mail,
  Save,
  ScrollText,
  Trash2,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { Job, JobStatus, SystemAIStatus } from "@/lib/types";
import { Badge, Button, Drawer, Select, Textarea } from "@/components/ui/primitives";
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
    onSuccess: (updated) => {
      onJobUpdated(updated);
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
            <h2 className="font-display text-xl font-semibold text-[var(--ink-primary)] leading-snug">
              {job.title}
            </h2>
            <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-[var(--ink-secondary)]">
              <span className="font-medium text-[var(--ink-primary)]">{job.company}</span>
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
              className="h-8 text-xs"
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
                className="btn-tactile inline-flex h-8 items-center gap-1 rounded-[2px] border border-[var(--border-strong)] px-2.5 text-xs font-medium text-[var(--ink-primary)] hover:bg-[var(--bg-subtle)]"
              >
                Abrir vaga
                <ExternalLink className="h-3.5 w-3.5" strokeWidth={1.75} />
              </a>
            )}

            <button
              type="button"
              onClick={onClose}
              aria-label="Fechar painel"
              className="btn-tactile rounded-[2px] p-1.5 text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)] cursor-pointer"
            >
              <X className="h-4 w-4" strokeWidth={1.75} />
            </button>
          </div>
        </div>

        {/* Studio tabs */}
        <div className="mt-4 flex items-center gap-1 border-t border-[var(--border-hairline)] pt-3">
          <button
            type="button"
            onClick={() => setTab("description")}
            className={`btn-tactile inline-flex items-center gap-1.5 rounded-[2px] px-3 py-1.5 text-xs font-medium cursor-pointer ${
              tab === "description"
                ? "bg-[var(--bg-rail)] text-white"
                : "text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
            }`}
          >
            <ScrollText className="h-3.5 w-3.5" strokeWidth={1.75} />
            Descrição &amp; Notas
          </button>
          <button
            type="button"
            onClick={() => setTab("resume")}
            className={`btn-tactile inline-flex items-center gap-1.5 rounded-[2px] px-3 py-1.5 text-xs font-medium cursor-pointer ${
              tab === "resume"
                ? "bg-[var(--bg-rail)] text-white"
                : "text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
            }`}
          >
            <FileText className="h-3.5 w-3.5" strokeWidth={1.75} />
            Currículo ATS (LaTeX/PDF)
            {job.resume_count > 0 && (
              <span className="ml-1 rounded-[2px] bg-white/20 px-1 font-mono-data text-[10px]">
                {job.resume_count}
              </span>
            )}
          </button>
          <button
            type="button"
            onClick={() => setTab("letter")}
            className={`btn-tactile inline-flex items-center gap-1.5 rounded-[2px] px-3 py-1.5 text-xs font-medium cursor-pointer ${
              tab === "letter"
                ? "bg-[var(--bg-rail)] text-white"
                : "text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
            }`}
          >
            <Mail className="h-3.5 w-3.5" strokeWidth={1.75} />
            Cartas (Apresentação / Recomendação)
            {job.letter_count > 0 && (
              <span className="ml-1 rounded-[2px] bg-white/20 px-1 font-mono-data text-[10px]">
                {job.letter_count}
              </span>
            )}
          </button>
        </div>
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto px-6 py-5">
        {tab === "description" && (
          <div className="space-y-4">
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
                    disabled={fetchDescMutation.isPending}
                    onClick={() => fetchDescMutation.mutate()}
                  >
                    {fetchDescMutation.isPending ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" strokeWidth={1.75} />
                    ) : (
                      <Globe className="h-3.5 w-3.5" strokeWidth={1.75} />
                    )}
                    {fetchDescMutation.isPending ? "Extraindo..." : "Extrair da página"}
                  </Button>
                )}
                <Button
                  size="sm"
                  variant="primary"
                  disabled={updateMutation.isPending}
                  onClick={() => updateMutation.mutate({ description, notes })}
                >
                  <Save className="h-3.5 w-3.5" strokeWidth={1.75} />
                  Salvar
                </Button>
              </div>
            </div>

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
                onClick={() => {
                  if (window.confirm("Remover esta vaga e todos os currículos/cartas associados?")) {
                    deleteMutation.mutate();
                  }
                }}
              >
                <Trash2 className="h-3.5 w-3.5" strokeWidth={1.75} />
                Excluir vaga
              </Button>
              <Button
                size="sm"
                variant="primary"
                onClick={() => setTab("resume")}
              >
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
