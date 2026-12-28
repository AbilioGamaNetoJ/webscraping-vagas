import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ExternalLink,
  FileText,
  Mail,
  Plus,
  Radar,
  Search,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { Job, SystemAIStatus } from "@/lib/types";
import { Badge, Button, Input, Select } from "@/components/ui/primitives";
import { JobDetailDrawer, type StudioTab } from "@/components/jobs/JobDetailDrawer";
import { ManualJobModal } from "@/components/jobs/ManualJobModal";
import { ScrapeLauncherModal } from "@/components/scrapes/ScrapeLauncherModal";
import { ScrapeLiveConsole } from "@/components/scrapes/ScrapeLiveConsole";

const STATUS_LABEL: Record<string, { label: string; tone: "neutral" | "accent" | "warn" | "danger" | "outline" }> = {
  nova: { label: "Nova", tone: "outline" },
  salva: { label: "Salva", tone: "warn" },
  candidatada: { label: "Candidatada", tone: "accent" },
  entrevista: { label: "Entrevista", tone: "accent" },
  descartada: { label: "Descartada", tone: "danger" },
};

interface JobsPageProps {
  aiStatus?: SystemAIStatus;
  liveRunId: string | null;
  onStartScrapeRun: (runId: string) => void;
  onScrapeFinished: () => void;
}

export function JobsPage({
  aiStatus,
  liveRunId,
  onStartScrapeRun,
  onScrapeFinished,
}: JobsPageProps) {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [source, setSource] = useState("");
  const [modality, setModality] = useState("");
  const [level, setLevel] = useState("");
  const [status, setStatus] = useState("");
  const [onlyWithResume, setOnlyWithResume] = useState(false);

  const [selectedJob, setSelectedJob] = useState<Job | null>(null);
  const [studioTab, setStudioTab] = useState<StudioTab>("description");
  const [showScrapeModal, setShowScrapeModal] = useState(false);
  const [showManualModal, setShowManualModal] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["jobs", search, source, modality, level, status, onlyWithResume],
    queryFn: () =>
      api.listJobs({
        q: search,
        source,
        modality,
        level,
        status,
        has_resume: onlyWithResume ? true : undefined,
      }),
  });

  const jobs = data?.items || [];
  const counts = data?.counts || {
    total: 0,
    nova: 0,
    candidatada: 0,
    with_resume: 0,
    with_letter: 0,
  };

  const hasFilters = Boolean(search || source || modality || level || status || onlyWithResume);

  const openStudio = (job: Job, tab: StudioTab) => {
    setSelectedJob(job);
    setStudioTab(tab);
  };

  return (
    <div className="mx-auto max-w-[1440px] px-6 py-6 space-y-5">
      {/* Top workspace header */}
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-[var(--border-hairline)] pb-4">
        <div>
          <h1 className="font-display text-2xl font-semibold tracking-[-0.02em] text-[var(--ink-primary)]">
            Vagas coletadas
          </h1>
          <div className="mt-1.5 flex flex-wrap items-center gap-4 text-xs text-[var(--ink-secondary)] tabular">
            <span>
              Total: <strong className="font-mono-data text-[var(--ink-primary)]">{counts.total}</strong>
            </span>
            <span>
              Novas: <strong className="font-mono-data text-[var(--ink-primary)]">{counts.nova}</strong>
            </span>
            <span>
              Candidatadas:{" "}
              <strong className="font-mono-data text-[var(--accent-primary)]">{counts.candidatada}</strong>
            </span>
            <span>
              Com currículo ATS:{" "}
              <strong className="font-mono-data text-[var(--ink-primary)]">{counts.with_resume}</strong>
            </span>
            <span>
              Com carta:{" "}
              <strong className="font-mono-data text-[var(--ink-primary)]">{counts.with_letter}</strong>
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button variant="secondary" onClick={() => setShowManualModal(true)}>
            <Plus className="h-4 w-4" strokeWidth={1.75} />
            Vaga Manual
          </Button>
          <Button variant="primary" onClick={() => setShowScrapeModal(true)}>
            <Radar className="h-4 w-4" strokeWidth={1.75} />
            Iniciar Web Scraping
          </Button>
        </div>
      </header>

      {/* Live scraping console when active */}
      {liveRunId && (
        <ScrapeLiveConsole
          runId={liveRunId}
          onFinished={() => {
            onScrapeFinished();
            qc.invalidateQueries({ queryKey: ["jobs"] });
          }}
        />
      )}

      {/* Filter bar */}
      <div className="flex flex-wrap items-center gap-2.5 rounded-[2px] border border-[var(--border-hairline)] bg-[var(--bg-surface)] p-3">
        <div className="relative min-w-[220px] flex-1">
          <Search
            className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--ink-muted)]"
            strokeWidth={1.75}
          />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filtrar por título, empresa, cidade ou descrição..."
            className="pl-8"
          />
        </div>

        <Select value={source} onChange={(e) => setSource(e.target.value)} aria-label="Filtrar por fonte">
          <option value="">Todas as fontes</option>
          <option value="LinkedIn">LinkedIn</option>
          <option value="Vagas.com.br">Vagas.com.br</option>
          <option value="Catho">Catho</option>
          <option value="Indeed">Indeed</option>
          <option value="Glassdoor">Glassdoor</option>
          <option value="Manual">Manual</option>
        </Select>

        <Select
          value={modality}
          onChange={(e) => setModality(e.target.value)}
          aria-label="Filtrar por modalidade"
        >
          <option value="">Todas modalidades</option>
          <option value="Remota">Remota</option>
          <option value="Híbrida">Híbrida</option>
          <option value="Presencial">Presencial</option>
        </Select>

        <Select value={level} onChange={(e) => setLevel(e.target.value)} aria-label="Filtrar por nível">
          <option value="">Todos os níveis</option>
          <option value="Júnior">Júnior</option>
          <option value="Pleno">Pleno</option>
          <option value="Sênior">Sênior</option>
          <option value="Não especificado">Não especificado</option>
        </Select>

        <Select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filtrar por status">
          <option value="">Todos os status</option>
          <option value="nova">Nova</option>
          <option value="salva">Salva</option>
          <option value="candidatada">Candidatada</option>
          <option value="entrevista">Entrevista</option>
          <option value="descartada">Descartada</option>
        </Select>

        <label className="inline-flex items-center gap-1.5 px-2 text-xs text-[var(--ink-secondary)] cursor-pointer select-none">
          <input
            type="checkbox"
            checked={onlyWithResume}
            onChange={(e) => setOnlyWithResume(e.target.checked)}
            className="accent-[var(--accent-primary)]"
          />
          Com currículo
        </label>

        {hasFilters && (
          <Button
            size="sm"
            variant="ghost"
            onClick={() => {
              setSearch("");
              setSource("");
              setModality("");
              setLevel("");
              setStatus("");
              setOnlyWithResume(false);
            }}
          >
            <X className="h-3.5 w-3.5" strokeWidth={1.75} />
            Limpar
          </Button>
        )}
      </div>

      {/* Column-based Jobs Table (replaces Excel/CSV) */}
      <div className="overflow-x-auto rounded-[2px] border border-[var(--border-hairline)] bg-[var(--bg-surface)]">
        <table className="w-full border-collapse text-left text-[13px]">
          <thead>
            <tr className="border-b border-[var(--border-hairline)] bg-[var(--bg-canvas)] text-[11px] font-semibold uppercase tracking-[0.04em] text-[var(--ink-secondary)]">
              <th className="px-4 py-2.5">Vaga &amp; Empresa</th>
              <th className="px-3 py-2.5">Fonte</th>
              <th className="px-3 py-2.5">Modalidade</th>
              <th className="px-3 py-2.5">Nível</th>
              <th className="px-3 py-2.5">Localização</th>
              <th className="px-3 py-2.5">Status</th>
              <th className="px-3 py-2.5 text-right">Ações</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-hairline)]">
            {isLoading ? (
              Array.from({ length: 6 }).map((_, idx) => (
                <tr key={idx} className="h-14">
                  <td colSpan={7} className="px-4 py-3">
                    <div className="h-4 w-2/3 rounded-[2px] bg-[var(--bg-subtle)]" />
                  </td>
                </tr>
              ))
            ) : jobs.length === 0 ? (
              <tr>
                <td colSpan={7} className="px-6 py-14 text-center">
                  <p className="text-sm font-medium text-[var(--ink-primary)]">
                    {hasFilters
                      ? "Nenhuma vaga corresponde aos filtros ativos."
                      : "Nenhuma vaga no banco local ainda."}
                  </p>
                  <p className="mt-1 text-xs text-[var(--ink-secondary)]">
                    {hasFilters
                      ? "Limpe ou ajuste os filtros acima para visualizar outras vagas."
                      : "Clique em \"Iniciar Web Scraping\" para buscar vagas nos portais ou adicione uma vaga manualmente."}
                  </p>
                </td>
              </tr>
            ) : (
              jobs.map((job) => {
                const st = STATUS_LABEL[job.status] || STATUS_LABEL.nova;
                return (
                  <tr
                    key={job.id}
                    className="group transition-[background-color] duration-150 hover:bg-[#f9f8f4]"
                  >
                    <td className="px-4 py-3 align-top">
                      <button
                        type="button"
                        onClick={() => openStudio(job, "description")}
                        className="text-left font-semibold text-[var(--ink-primary)] hover:text-[var(--accent-primary)] hover:underline cursor-pointer"
                      >
                        {job.title}
                      </button>
                      <div className="mt-0.5 text-xs text-[var(--ink-secondary)]">{job.company}</div>
                    </td>
                    <td className="px-3 py-3 align-top">
                      <Badge tone="neutral">{job.source}</Badge>
                    </td>
                    <td className="px-3 py-3 align-top">
                      <Badge tone={job.modality === "Remota" ? "accent" : "outline"}>
                        {job.modality}
                      </Badge>
                    </td>
                    <td className="px-3 py-3 align-top text-xs text-[var(--ink-secondary)]">
                      {job.level}
                    </td>
                    <td className="px-3 py-3 align-top text-xs text-[var(--ink-secondary)] max-w-[180px] truncate">
                      {job.location}
                    </td>
                    <td className="px-3 py-3 align-top">
                      <Badge tone={st.tone}>{st.label}</Badge>
                    </td>
                    <td className="px-3 py-3 align-top">
                      <div className="flex items-center justify-end gap-1.5">
                        <Button
                          size="sm"
                          variant={job.resume_count > 0 ? "primary" : "secondary"}
                          onClick={() => openStudio(job, "resume")}
                          title="Gerar ou visualizar currículo ATS em LaTeX/PDF"
                        >
                          <FileText className="h-3.5 w-3.5" strokeWidth={1.75} />
                          Currículo{job.resume_count > 0 ? ` (${job.resume_count})` : ""}
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => openStudio(job, "letter")}
                          title="Gerar carta de apresentação ou recomendação"
                        >
                          <Mail className="h-3.5 w-3.5" strokeWidth={1.75} />
                          Carta{job.letter_count > 0 ? ` (${job.letter_count})` : ""}
                        </Button>
                        {job.link && (
                          <a
                            href={job.link}
                            target="_blank"
                            rel="noreferrer"
                            aria-label={`Abrir anúncio de ${job.title}`}
                            className="btn-tactile inline-flex h-8 w-8 items-center justify-center rounded-[2px] border border-[var(--border-hairline)] text-[var(--ink-muted)] hover:border-[var(--border-strong)] hover:text-[var(--ink-primary)]"
                          >
                            <ExternalLink className="h-3.5 w-3.5" strokeWidth={1.75} />
                          </a>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* Drawers & Modals */}
      <JobDetailDrawer
        job={selectedJob}
        initialTab={studioTab}
        aiStatus={aiStatus}
        onClose={() => setSelectedJob(null)}
        onJobUpdated={(updated) => setSelectedJob(updated)}
        onJobDeleted={() => setSelectedJob(null)}
      />

      <ScrapeLauncherModal
        open={showScrapeModal}
        onClose={() => setShowScrapeModal(false)}
        onStarted={(runId) => onStartScrapeRun(runId)}
      />

      <ManualJobModal
        open={showManualModal}
        onClose={() => setShowManualModal(false)}
        onCreated={async (jobId) => {
          const created = await api.getJob(jobId);
          openStudio(created, "resume");
        }}
      />
    </div>
  );
}
