import React, { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Loader2, Square, XCircle } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { Badge, Button } from "@/components/ui/primitives";

interface ScrapeLiveConsoleProps {
  runId: string;
  onFinished?: () => void;
}

export function ScrapeLiveConsole({ runId, onFinished }: ScrapeLiveConsoleProps) {
  const qc = useQueryClient();
  const [logs, setLogs] = useState<string[]>([]);
  const [cancelling, setCancelling] = useState(false);
  const [sourceStatus, setSourceStatus] = useState<
    Record<string, { status: string; found?: number }>
  >({});
  const [doneState, setDoneState] = useState<{
    status: string;
    total_found: number;
    total_after_filters: number;
    total_new_saved: number;
  } | null>(null);
  const logEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setLogs([]);
    setSourceStatus({});
    setDoneState(null);
    setCancelling(false);

    const es = new EventSource(`/api/scrapes/${runId}/stream`);

    es.addEventListener("log", (ev) => {
      try {
        const data = JSON.parse((ev as MessageEvent).data);
        setLogs((prev) => [...prev, data.message]);
      } catch {
        // ignore
      }
    });

    es.addEventListener("source_start", (ev) => {
      try {
        const data = JSON.parse((ev as MessageEvent).data);
        setSourceStatus((prev) => ({ ...prev, [data.source]: { status: "running" } }));
      } catch {
        // ignore
      }
    });

    es.addEventListener("source_done", (ev) => {
      try {
        const data = JSON.parse((ev as MessageEvent).data);
        setSourceStatus((prev) => ({
          ...prev,
          [data.source]: { status: data.status, found: data.found },
        }));
      } catch {
        // ignore
      }
    });

    es.addEventListener("complete", (ev) => {
      try {
        const data = JSON.parse((ev as MessageEvent).data);
        setDoneState(data);
        qc.invalidateQueries({ queryKey: ["jobs"] });
        qc.invalidateQueries({ queryKey: ["scrapes"] });
        qc.invalidateQueries({ queryKey: ["active-scrape"] });
        if (onFinished) onFinished();
      } catch {
        // ignore
      }
      es.close();
    });

    es.addEventListener("error", () => {
      es.close();
    });

    return () => es.close();
  }, [runId, qc, onFinished]);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  const handleCancel = async () => {
    setCancelling(true);
    try {
      await api.cancelScrape(runId);
      toast.info("Cancelamento enviado.");
    } catch (err) {
      toast.error((err as Error).message);
      setCancelling(false);
    }
  };

  return (
    <div className="overflow-hidden rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] shadow-[var(--shadow-sm)]">
      {!doneState && (
        <div className="progress-track h-1 w-full">
          <div className="progress-bar-indeterminate" />
        </div>
      )}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-hairline)] px-5 py-3.5">
        <div className="flex items-center gap-2.5">
          {!doneState ? (
            <Loader2
              className="h-4 w-4 animate-spin [animation-duration:700ms] text-[var(--accent-primary)]"
              strokeWidth={2}
            />
          ) : doneState.status === "completed" ? (
            <CheckCircle2
              className="animate-check-pop h-4 w-4 text-[var(--signal-success)]"
              strokeWidth={2}
            />
          ) : (
            <XCircle className="h-4 w-4 text-[var(--signal-warn)]" strokeWidth={2} />
          )}
          <span className="text-sm font-semibold text-[var(--ink-primary)]">
            {!doneState
              ? "Coleta em andamento..."
              : doneState.status === "completed"
                ? `Coleta concluída — ${doneState.total_new_saved} nova(s) vaga(s) salva(s)`
                : `Coleta finalizada (${doneState.status})`}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {Object.entries(sourceStatus).map(([src, st]) => (
            <Badge
              key={src}
              tone={st.status === "ok" ? "success" : st.status === "error" ? "danger" : "warn"}
              className="font-mono-data"
            >
              {src}
              {st.found !== undefined ? `: ${st.found}` : "..."}
            </Badge>
          ))}
          {!doneState && (
            <Button
              size="sm"
              variant="danger"
              loading={cancelling}
              loadingLabel="Cancelando..."
              onClick={handleCancel}
            >
              <Square className="h-3 w-3" strokeWidth={1.85} />
              Cancelar
            </Button>
          )}
        </div>
      </div>

      <div className="max-h-56 overflow-y-auto bg-[var(--terminal-bg)] px-5 py-3.5 font-mono-data text-[12px] leading-relaxed text-[var(--terminal-ink)]">
        {logs.length === 0 ? (
          <div className="text-[var(--terminal-muted)]">Conectando ao stream de coleta...</div>
        ) : (
          logs.map((line, i) => (
            <div key={i} className="whitespace-pre-wrap break-words">
              {line}
            </div>
          ))
        )}
        <div ref={logEndRef} />
      </div>
    </div>
  );
}
