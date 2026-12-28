import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy, Download, RefreshCw, Save, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type {
  GeneratedLetter,
  Job,
  LanguageOption,
  LetterType,
  RecommenderInfo,
  SystemAIStatus,
} from "@/lib/types";
import { useSaveFeedback } from "@/lib/useSaveFeedback";
import {
  Badge,
  Button,
  Input,
  OperationProgressBar,
  Select,
  Skeleton,
  Textarea,
  cn,
} from "@/components/ui/primitives";
import { JobKnowledgeSelector } from "@/components/jobs/JobKnowledgeSelector";

interface LetterStudioProps {
  job: Job;
  aiStatus?: SystemAIStatus;
}

const EMPTY_REC: RecommenderInfo = {
  name: "",
  role: "",
  organization: "",
  relationship: "",
  contact: "",
};

export function LetterStudio({ job, aiStatus }: LetterStudioProps) {
  const qc = useQueryClient();
  const { saved: editSaved, triggerSaved: triggerEditSaved } = useSaveFeedback();
  const { saved: copied, triggerSaved: triggerCopied } = useSaveFeedback(1600);
  const { data: letters = [], isLoading } = useQuery({
    queryKey: ["job-letters", job.id],
    queryFn: () => api.listLetters(job.id),
  });

  const [letterType, setLetterType] = useState<LetterType>("cover_letter");
  const [provider, setProvider] = useState("");
  const [language, setLanguage] = useState<LanguageOption>("auto");
  const [selectedDocIds, setSelectedDocIds] = useState<string[] | null>(null);
  const [instructions, setInstructions] = useState("");
  const [recommender, setRecommender] = useState<RecommenderInfo>(EMPTY_REC);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [editableText, setEditableText] = useState("");
  const [revisionInstructions, setRevisionInstructions] = useState("");

  useEffect(() => {
    if (aiStatus?.settings.default_provider && !provider) {
      setProvider(aiStatus.settings.default_provider);
    }
  }, [aiStatus, provider]);

  const filteredLetters = letters.filter((l) => l.letter_type === letterType);
  const activeLetter: GeneratedLetter | undefined =
    filteredLetters.find((l) => l.id === selectedId) || filteredLetters[0];

  useEffect(() => {
    if (activeLetter) {
      setEditableText(activeLetter.content_text);
    } else {
      setEditableText("");
    }
  }, [activeLetter?.id, activeLetter?.content_text]);

  const generateMutation = useMutation({
    mutationFn: () =>
      api.generateLetter(job.id, {
        letter_type: letterType,
        provider: provider || undefined,
        language,
        user_instructions: instructions,
        recommender_info: recommender,
        knowledge_doc_ids: selectedDocIds ?? undefined,
      }),
    onSuccess: (created) => {
      toast.success(`Carta v${created.version} gerada com PDF em LaTeX.`);
      setSelectedId(created.id);
      qc.invalidateQueries({ queryKey: ["job-letters", job.id] });
      qc.invalidateQueries({ queryKey: ["jobs"] });
    },
    onError: (err: Error) => toast.error(err.message, { duration: 8000 }),
  });

  const regenerateMutation = useMutation({
    mutationFn: () =>
      api.regenerateLetter(job.id, activeLetter!.id, {
        provider: provider || undefined,
        language,
        user_instructions: revisionInstructions,
        recommender_info: letterType === "recommendation_letter" ? recommender : undefined,
        knowledge_doc_ids: selectedDocIds ?? undefined,
      }),
    onSuccess: (created) => {
      toast.success(`Carta revisada (v${created.version}) gerada.`);
      setSelectedId(created.id);
      setRevisionInstructions("");
      qc.invalidateQueries({ queryKey: ["job-letters", job.id] });
    },
    onError: (err: Error) => toast.error(err.message, { duration: 8000 }),
  });

  const saveEditMutation = useMutation({
    mutationFn: () => api.updateLetter(activeLetter!.id, editableText),
    onSuccess: () => {
      triggerEditSaved();
      toast.success("Texto salvo e PDF atualizado.");
      qc.invalidateQueries({ queryKey: ["job-letters", job.id] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const handleCopy = async () => {
    if (!editableText.trim()) return;
    await navigator.clipboard.writeText(editableText);
    triggerCopied();
    toast.success("Texto copiado para a área de transferência.");
  };

  const busy = generateMutation.isPending || regenerateMutation.isPending;

  return (
    <div className="space-y-5 animate-page-enter">
      {/* Mode switcher */}
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => {
            setLetterType("cover_letter");
            setSelectedId(null);
          }}
          className={cn(
            "chip-interactive rounded-xl border px-4 py-2 text-xs font-medium cursor-pointer",
            letterType === "cover_letter"
              ? "border-[var(--accent-primary)] bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] font-semibold"
              : "border-[var(--border-strong)] bg-[var(--bg-surface)] text-[var(--ink-secondary)] hover:text-[var(--ink-primary)]"
          )}
        >
          Carta de Apresentação (1ª pessoa)
        </button>
        <button
          type="button"
          onClick={() => {
            setLetterType("recommendation_letter");
            setSelectedId(null);
          }}
          className={cn(
            "chip-interactive rounded-xl border px-4 py-2 text-xs font-medium cursor-pointer",
            letterType === "recommendation_letter"
              ? "border-[var(--accent-primary)] bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] font-semibold"
              : "border-[var(--border-strong)] bg-[var(--bg-surface)] text-[var(--ink-secondary)] hover:text-[var(--ink-primary)]"
          )}
        >
          Carta de Recomendação (3ª pessoa)
        </button>
      </div>

      {/* Controls */}
      <div className="rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-canvas)]/80 p-4 space-y-3">
        {letterType === "recommendation_letter" && (
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            <Input
              value={recommender.name}
              onChange={(e) => setRecommender({ ...recommender, name: e.target.value })}
              placeholder="Nome do recomendador (opcional — usa [PREENCHER] se vazio)"
            />
            <Input
              value={recommender.role}
              onChange={(e) => setRecommender({ ...recommender, role: e.target.value })}
              placeholder="Cargo do recomendador (ex.: Coordenador / Cliente)"
            />
            <Input
              value={recommender.organization}
              onChange={(e) => setRecommender({ ...recommender, organization: e.target.value })}
              placeholder="Empresa / Escola / Projeto"
            />
            <Input
              value={recommender.relationship}
              onChange={(e) => setRecommender({ ...recommender, relationship: e.target.value })}
              placeholder="Relação (ex.: Cliente em projeto de e-commerce)"
            />
          </div>
        )}

        <div className="flex flex-wrap items-end gap-3">
          <div className="min-w-[200px] flex-1">
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Provedor de IA
            </label>
            <Select value={provider} onChange={(e) => setProvider(e.target.value)} className="w-full">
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
            disabled={busy}
            loading={generateMutation.isPending}
            loadingLabel="Gerando carta..."
            onClick={() => generateMutation.mutate()}
          >
            <Sparkles className="h-4 w-4" strokeWidth={1.85} />
            {letterType === "recommendation_letter"
              ? "Gerar Carta de Recomendação"
              : "Gerar Carta de Apresentação"}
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
            Instruções para a carta (tom, tamanho, projetos a enfatizar)
          </label>
          <Textarea
            rows={2}
            value={instructions}
            onChange={(e) => setInstructions(e.target.value)}
            placeholder="Ex.: Tom direto, destacar entregas em Next.js + PostgreSQL e autonomia com clientes..."
          />
        </div>
      </div>

      <OperationProgressBar
        active={generateMutation.isPending || regenerateMutation.isPending || saveEditMutation.isPending}
        label={
          saveEditMutation.isPending
            ? "Salvando edição da carta e atualizando PDF..."
            : regenerateMutation.isPending
              ? "Revisando carta com suas instruções..."
              : "Escrevendo carta personalizada e gerando PDF..."
        }
      />

      {/* Active letter editor & revision */}
      {isLoading ? (
        <div className="space-y-3 py-2">
          <Skeleton className="h-7 w-28 rounded-lg" />
          <Skeleton className="h-64 w-full rounded-2xl" />
        </div>
      ) : activeLetter ? (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-hairline)] pb-3">
            <div className="flex flex-wrap items-center gap-1.5">
              {filteredLetters.map((l) => (
                <button
                  key={l.id}
                  type="button"
                  onClick={() => setSelectedId(l.id)}
                  className={cn(
                    "chip-interactive rounded-lg border px-2.5 py-1 font-mono-data text-xs cursor-pointer",
                    l.id === activeLetter.id
                      ? "border-[var(--accent-primary)] bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] font-semibold"
                      : "border-[var(--border-hairline)] bg-[var(--bg-surface)] text-[var(--ink-secondary)] hover:text-[var(--ink-primary)]"
                  )}
                >
                  v{l.version}
                </button>
              ))}
              <Badge tone="neutral" className="font-mono-data">
                {activeLetter.language} · {activeLetter.provider}
              </Badge>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              <Button size="sm" variant="secondary" onClick={handleCopy}>
                {copied ? (
                  <span className="animate-check-pop inline-flex items-center gap-1.5 text-[var(--signal-success)]">
                    <Check className="h-3.5 w-3.5" strokeWidth={2.4} />
                    Copiado!
                  </span>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" strokeWidth={1.75} />
                    Copiar texto
                  </>
                )}
              </Button>
              <Button
                size="sm"
                variant="secondary"
                disabled={editableText === activeLetter.content_text && !editSaved}
                loading={saveEditMutation.isPending}
                loadingLabel="Salvando..."
                saved={editSaved}
                savedLabel="Salvo!"
                onClick={() => saveEditMutation.mutate()}
              >
                <Save className="h-3.5 w-3.5" strokeWidth={1.75} />
                Salvar edição
              </Button>
              <a
                href={`/api/letters/${activeLetter.id}/pdf?download=true`}
                download={
                  activeLetter.letter_type === "recommendation_letter"
                    ? "abiliogama_carta_recomendacao.pdf"
                    : "abiliogama_carta_apresentacao.pdf"
                }
                className="btn-tactile btn-lift btn-primary-glow inline-flex h-8 items-center gap-1.5 rounded-lg border border-[var(--accent-primary)] bg-[var(--accent-primary)] px-3 text-xs font-medium text-[var(--ink-on-accent)] hover:bg-[var(--accent-primary-hover)]"
              >
                <Download className="h-3.5 w-3.5" strokeWidth={1.75} />
                Baixar PDF
              </a>
            </div>
          </div>

          <Textarea
            rows={14}
            value={editableText}
            onChange={(e) => setEditableText(e.target.value)}
            className="text-[13.5px] leading-relaxed"
          />

          <div className="rounded-2xl border border-[var(--signal-warn-border)] bg-[var(--signal-warn-soft)] p-4 space-y-3">
            <div className="text-xs font-semibold text-[var(--signal-warn-ink)]">
              Refazer carta v{activeLetter.version} com instruções de ajuste
            </div>
            <Textarea
              rows={2}
              value={revisionInstructions}
              onChange={(e) => setRevisionInstructions(e.target.value)}
              placeholder="Ex.: Deixe mais curta (3 parágrafos), remova menção à escola e enfatize os 64 testes unitários no Rei do Picadão."
              className="bg-[var(--bg-surface)]"
            />
            <div className="flex justify-end">
              <Button
                variant="warn"
                disabled={revisionInstructions.trim().length < 3 || busy}
                loading={regenerateMutation.isPending}
                loadingLabel="Refazendo carta..."
                onClick={() => regenerateMutation.mutate()}
              >
                <RefreshCw className="h-4 w-4" strokeWidth={1.75} />
                Refazer Carta
              </Button>
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-[var(--border-strong)] bg-[var(--bg-canvas)]/40 px-6 py-12 text-center">
          <p className="text-sm font-semibold text-[var(--ink-primary)]">
            Nenhuma{" "}
            {letterType === "recommendation_letter"
              ? "carta de recomendação"
              : "carta de apresentação"}{" "}
            gerada para esta vaga.
          </p>
          <p className="mt-1 text-xs text-[var(--ink-secondary)]">
            Adicione instruções opcionais acima e clique em gerar para criar a carta em texto e PDF.
          </p>
        </div>
      )}
    </div>
  );
}
