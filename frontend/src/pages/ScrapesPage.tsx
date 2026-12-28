import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Radar } from "lucide-react";
import { api } from "@/lib/api";
import { Badge, Button, Skeleton } from "@/components/ui/primitives";
import { ScrapeLauncherModal } from "@/components/scrapes/ScrapeLauncherModal";
import { ScrapeLiveConsole } from "@/components/scrapes/ScrapeLiveConsole";

interface ScrapesPageProps {
  liveRunId: string | null;
  onStartScrapeRun: (runId: string) => void;
  onScrapeFinished: () => void;
}

export function ScrapesPage({ liveRunId, onStartScrapeRun, onScrapeFinished }: ScrapesPageProps) {
  const { data: runs = [], isLoading } = useQuery({
    queryKey: ["scrapes"],
    queryFn: api.listScrapes,
  });
  const [showModal, setShowModal] = useState(false);
  const [expandedRunId, setExpandedRunId] = useState<string | null>(null);

  return (
    <div className="mx-auto max-w-[1200px] px-6 py-7 space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-[var(--border-hairline)] pb-4">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-[-0.025em] text-[var(--ink-primary)]">
            Histórico de coletas
          </h1>
          <p className="mt-1 text-xs text-[var(--ink-secondary)]">
            Acompanhe execuções em tempo real, filtros utilizados e quantidade de vagas novas por portal.
          </p>
        </div>
        <Button variant="primary" onClick={() => setShowModal(true)}>
          <Radar className="h-4 w-4" strokeWidth={1.85} />
          Nova Coleta com Filtros
        </Button>
      </header>

      {liveRunId && <ScrapeLiveConsole runId={liveRunId} onFinished={onScrapeFinished} />}

      <div className="overflow-x-auto rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] shadow-[var(--shadow-sm)]">
        <table className="w-full border-collapse text-left text-[13px]">
          <thead>
            <tr className="border-b border-[var(--border-hairline)] bg-[var(--bg-canvas)]/70 text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--ink-muted)]">
              <th className="px-5 py-3">Início</th>
              <th className="px-3 py-3">Status</th>
              <th className="px-3 py-3">Fontes</th>
              <th className="px-3 py-3">Encontradas</th>
              <th className="px-3 py-3">Após filtro</th>
              <th className="px-3 py-3">Novas salvas</th>
              <th className="px-5 py-3 text-right">Logs</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-hairline)]">
            {isLoading ? (
              Array.from({ length: 4 }).map((_, i) => (
                <tr key={i}>
                  <td className="px-5 py-4">
                    <Skeleton className="h-4 w-36" />
                  </td>
                  <td className="px-3 py-4">
                    <Skeleton className="h-5 w-20 rounded-full" />
                  </td>
                  <td className="px-3 py-4">
                    <div className="flex gap-1.5">
                      <Skeleton className="h-5 w-16 rounded-full" />
                      <Skeleton className="h-5 w-16 rounded-full" />
                    </div>
                  </td>
                  <td className="px-3 py-4">
                    <Skeleton className="h-4 w-8" />
                  </td>
                  <td className="px-3 py-4">
                    <Skeleton className="h-4 w-8" />
                  </td>
                  <td className="px-3 py-4">
                    <Skeleton className="h-4 w-10" />
                  </td>
                  <td className="px-5 py-4 text-right">
                    <Skeleton className="ml-auto h-7 w-16 rounded-lg" />
                  </td>
                </tr>
              ))
            ) : runs.length === 0 ? (
              <tr>
                <td colSpan={7} className="px-6 py-14 text-center text-xs text-[var(--ink-secondary)]">
                  Nenhuma coleta executada ainda.
                </td>
              </tr>
            ) : (
              runs.map((run) => (
                <React.Fragment key={run.id}>
                  <tr className="transition-[background-color] duration-150 hover:bg-[var(--bg-row-hover)]">
                    <td className="px-5 py-3.5 font-mono-data text-xs text-[var(--ink-secondary)]">
                      {new Date(run.started_at).toLocaleString("pt-BR")}
                    </td>
                    <td className="px-3 py-3.5">
                      <Badge
                        tone={
                          run.status === "completed"
                            ? "success"
                            : run.status === "running"
                              ? "warn"
                              : run.status === "failed"
                                ? "danger"
                                : "neutral"
                        }
                      >
                        {run.status}
                      </Badge>
                    </td>
                    <td className="px-3 py-3.5">
                      <div className="flex flex-wrap gap-1">
                        {(run.filters_json?.sources || []).map((s) => (
                          <Badge key={s} tone="neutral">
                            {s}
                          </Badge>
                        ))}
                      </div>
                    </td>
                    <td className="px-3 py-3.5 font-mono-data text-xs">{run.total_found}</td>
                    <td className="px-3 py-3.5 font-mono-data text-xs">{run.total_after_filters}</td>
                    <td className="px-3 py-3.5 font-mono-data text-xs font-semibold text-[var(--accent-primary)]">
                      +{run.total_new_saved}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() =>
                          setExpandedRunId(expandedRunId === run.id ? null : run.id)
                        }
                      >
                        {expandedRunId === run.id ? "Ocultar" : "Ver logs"}
                      </Button>
                    </td>
                  </tr>
                  {expandedRunId === run.id && (
                    <tr>
                      <td colSpan={7} className="bg-[var(--terminal-bg)] px-5 py-4">
                        <pre className="max-h-56 overflow-y-auto whitespace-pre-wrap font-mono-data text-[11.5px] text-[var(--terminal-ink)]">
                          {run.logs_text || "Sem logs registrados."}
                        </pre>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))
            )}
          </tbody>
        </table>
      </div>

      <ScrapeLauncherModal
        open={showModal}
        onClose={() => setShowModal(false)}
        onStarted={(runId) => onStartScrapeRun(runId)}
      />
    </div>
  );
}
