import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BookOpen, Check, ChevronDown, RotateCcw, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import type { LanguageOption } from "@/lib/types";
import { Badge, Button, Skeleton, cn } from "@/components/ui/primitives";

interface JobKnowledgeSelectorProps {
  jobId: string;
  language: LanguageOption;
  /** null = automatic per-job selection; string[] = explicit user override */
  selectedDocIds: string[] | null;
  onChangeSelectedDocIds: (ids: string[] | null) => void;
}

export function JobKnowledgeSelector({
  jobId,
  language,
  selectedDocIds,
  onChangeSelectedDocIds,
}: JobKnowledgeSelectorProps) {
  const [expanded, setExpanded] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["knowledge-recommend", jobId, language],
    queryFn: () => api.recommendKnowledgeForJob(jobId, language),
  });

  if (isLoading) {
    return (
      <div className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3.5 py-2.5">
        <Skeleton className="h-4 w-64" />
      </div>
    );
  }

  if (!data) return null;

  const isCustom = selectedDocIds !== null;
  const effectiveIds = new Set(isCustom ? selectedDocIds : data.recommended_doc_ids);
  const selectedCount = data.documents.filter((d) => effectiveIds.has(d.id)).length;

  const toggleDoc = (docId: string) => {
    const next = new Set(effectiveIds);
    if (next.has(docId)) {
      next.delete(docId);
    } else {
      next.add(docId);
    }
    onChangeSelectedDocIds(Array.from(next));
  };

  return (
    <div className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3.5 py-2.5 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2 min-w-0">
          <BookOpen className="h-3.5 w-3.5 shrink-0 text-[var(--accent-primary)]" strokeWidth={1.9} />
          <span className="text-xs font-semibold text-[var(--ink-primary)]">
            Base de conhecimento
          </span>
          <Badge tone={isCustom ? "warn" : "accent"}>
            {!isCustom && <Sparkles className="h-3 w-3" strokeWidth={2} />}
            {isCustom ? "Personalizado" : "Automático por vaga"}
          </Badge>
          <Badge tone="neutral" className="font-mono-data">
            {data.detected_profile === "teaching" ? "Docência" : "Dev"} · {data.detected_language}
          </Badge>
          <span className="font-mono-data text-[11px] text-[var(--ink-muted)]">
            {selectedCount}/{data.documents.length} docs
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          {isCustom && (
            <Button
              size="sm"
              variant="ghost"
              onClick={() => onChangeSelectedDocIds(null)}
              title="Restaurar seleção automática para esta vaga"
            >
              <RotateCcw className="h-3 w-3" strokeWidth={1.9} />
              Automático
            </Button>
          )}
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="btn-tactile inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-[var(--accent-primary)] hover:bg-[var(--accent-soft)] cursor-pointer"
          >
            {expanded ? "Ocultar" : "Escolher docs"}
            <ChevronDown
              className={cn(
                "h-3.5 w-3.5 transition-transform duration-150",
                expanded ? "rotate-180" : ""
              )}
              strokeWidth={2}
            />
          </button>
        </div>
      </div>

      <p className="text-[11.5px] text-[var(--ink-secondary)] leading-relaxed">
        {isCustom
          ? "Usando apenas os documentos marcados abaixo (+ regras de veracidade da IA)."
          : data.reason}
      </p>

      {expanded && (
        <div className="flex flex-wrap gap-1.5 border-t border-[var(--border-hairline)] pt-2.5">
          {data.documents.map((doc) => {
            const checked = effectiveIds.has(doc.id);
            const isRules = doc.doc_type === "ai_rules";
            return (
              <button
                key={doc.id}
                type="button"
                disabled={isRules}
                onClick={() => toggleDoc(doc.id)}
                title={
                  isRules
                    ? "Regras obrigatórias de veracidade da IA (sempre incluídas)"
                    : `${doc.title} (${doc.chars.toLocaleString("pt-BR")} caracteres)`
                }
                className={cn(
                  "chip-interactive inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-[11.5px] cursor-pointer disabled:cursor-default disabled:opacity-80",
                  checked
                    ? "border-[var(--accent-primary)] bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] font-medium"
                    : "border-[var(--border-hairline)] bg-[var(--bg-canvas)] text-[var(--ink-muted)] hover:text-[var(--ink-primary)]"
                )}
              >
                {checked && <Check className="h-3 w-3 shrink-0" strokeWidth={2.5} />}
                <span className="max-w-[240px] truncate">{doc.title}</span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
